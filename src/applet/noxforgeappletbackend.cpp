// SPDX-License-Identifier: MIT
#include "noxforgeappletbackend.h"
#include "noxforgepalette.h"

#include <QColor>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QHash>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QRegularExpression>
#include <QStandardPaths>
#include <QTextStream>

namespace NoxForge
{

namespace
{
QHash<QString, QHash<QString, QString>> readKdeIni(const QString &path)
{
    QHash<QString, QHash<QString, QString>> groups;
    QFile file(path);
    if (!file.open(QIODevice::ReadOnly | QIODevice::Text)) {
        return groups;
    }
    QString group;
    QTextStream in(&file);
    while (!in.atEnd()) {
        const QString line = in.readLine().trimmed();
        if (line.isEmpty() || line.startsWith(QLatin1Char('#')) || line.startsWith(QLatin1Char(';'))) {
            continue;
        }
        if (line.startsWith(QLatin1Char('[')) && line.endsWith(QLatin1Char(']'))) {
            group = line.mid(1, line.size() - 2).trimmed();
            continue;
        }
        const qsizetype eq = line.indexOf(QLatin1Char('='));
        if (eq > 0) {
            groups[group].insert(line.left(eq).trimmed(), line.mid(eq + 1).trimmed());
        }
    }
    return groups;
}

QColor parseAccentColor(const QString &raw)
{
    const QString trimmed = raw.trimmed();
    if (trimmed.isEmpty()) {
        return {};
    }
    if (trimmed.startsWith(QLatin1Char('#'))) {
        const QColor c(trimmed);
        return c.isValid() ? c : QColor();
    }
    const QStringList parts = trimmed.split(QLatin1Char(','), Qt::SkipEmptyParts);
    if (parts.size() >= 3) {
        bool okR = false, okG = false, okB = false;
        const int r = parts[0].trimmed().toInt(&okR);
        const int g = parts[1].trimmed().toInt(&okG);
        const int b = parts[2].trimmed().toInt(&okB);
        if (okR && okG && okB && r >= 0 && r <= 255 && g >= 0 && g <= 255 && b >= 0 && b <= 255) {
            return QColor(r, g, b);
        }
    }
    return {};
}

QString accentKeyForHex(const QString &hexUpper)
{
    static const QHash<QString, QString> kMatrix = {
        {QStringLiteral("#A3FF47"), QStringLiteral("lime")},
        {QStringLiteral("#22D3EE"), QStringLiteral("cyan")},
        {QStringLiteral("#A78BFA"), QStringLiteral("violet")},
        {QStringLiteral("#FBBF24"), QStringLiteral("amber")},
        {QStringLiteral("#FF8FA3"), QStringLiteral("crimson")},
        {QStringLiteral("#93C5FD"), QStringLiteral("ice")},
    };
    return kMatrix.value(hexUpper, QStringLiteral("custom"));
}
} // namespace

AppletBackend::AppletBackend(const QString &configDirOverride,
                             const QString &ctlExecutableOverride,
                             const QString &doctorExecutableOverride,
                             QObject *parent)
    : QObject(parent)
    , m_configDirOverride(configDirOverride)
    , m_ctlExecutable(resolveExecutable(QStringLiteral("noxforge-ctl"), ctlExecutableOverride))
    , m_doctorExecutable(resolveExecutable(QStringLiteral("noxforge-doctor"), doctorExecutableOverride))
{
    m_timeoutTimer.setSingleShot(true);
    connect(&m_timeoutTimer, &QTimer::timeout, this, &AppletBackend::handleProcessTimeout);

    connect(&m_watcher, &QFileSystemWatcher::fileChanged, this, [this](const QString &) {
        reloadState();
        ensureWatchedPaths();
    });
    connect(&m_watcher, &QFileSystemWatcher::directoryChanged, this, [this](const QString &) {
        reloadState();
        ensureWatchedPaths();
    });

    reloadState();
    ensureWatchedPaths();
}

AppletBackend::~AppletBackend()
{
    if (m_process) {
        m_process->disconnect(this);
        if (m_process->state() != QProcess::NotRunning) {
            m_process->kill();
            m_process->waitForFinished(1000);
        }
    }
}

QString AppletBackend::effectiveConfigDir() const
{
    if (!m_configDirOverride.isEmpty()) {
        return m_configDirOverride;
    }
    const QString xdg = qEnvironmentVariable("XDG_CONFIG_HOME");
    if (!xdg.isEmpty()) {
        return xdg;
    }
    const QString stdDir = QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation);
    return stdDir.isEmpty() ? (QDir::homePath() + QStringLiteral("/.config")) : stdDir;
}

QString AppletBackend::resolveExecutable(const QString &name, const QString &overridePath) const
{
    if (!overridePath.isEmpty()) {
        return overridePath;
    }
    const QString xdgData = qEnvironmentVariable("XDG_DATA_HOME");
    const QString dataHome = xdgData.isEmpty() ? (QDir::homePath() + QStringLiteral("/.local/share")) : xdgData;
    const QStringList candidates = {
        QStringLiteral("/usr/bin/") + name,
        dataHome + QStringLiteral("/noxforge/bin/") + name,
        QDir::homePath() + QStringLiteral("/.local/bin/") + name,
    };
    for (const QString &cand : candidates) {
        if (QFileInfo(cand).isExecutable()) {
            return cand;
        }
    }
    const QString fromPath = QStandardPaths::findExecutable(name);
    return fromPath.isEmpty() ? name : fromPath;
}

void AppletBackend::ensureWatchedPaths()
{
    const QString cfg = effectiveConfigDir();
    const QString nfDir = cfg + QStringLiteral("/noxforge");
    for (const QString &dir : {cfg, nfDir}) {
        if (QFileInfo::exists(dir) && !m_watcher.directories().contains(dir)) {
            m_watcher.addPath(dir);
        }
    }
    const QStringList files = {
        cfg + QStringLiteral("/kdeglobals"),
        cfg + QStringLiteral("/kwinrc"),
        cfg + QStringLiteral("/noxforgerc"),
        nfDir + QStringLiteral("/preferences.json"),
    };
    for (const QString &file : files) {
        if (QFileInfo::exists(file) && !m_watcher.files().contains(file)) {
            m_watcher.addPath(file);
        }
    }
}

void AppletBackend::reloadState()
{
    const QString cfg = effectiveConfigDir();
    const auto kdeglobals = readKdeIni(cfg + QStringLiteral("/kdeglobals"));
    const auto kwinrc = readKdeIni(cfg + QStringLiteral("/kwinrc"));

    const QString colorScheme = kdeglobals.value(QStringLiteral("General")).value(QStringLiteral("ColorScheme"));
    const bool obsidian = colorScheme.contains(QStringLiteral("obsidian"), Qt::CaseInsensitive);
    const QString nextProfile = obsidian ? QStringLiteral("obsidian") : QStringLiteral("graphite");

    const QString widgetStyle = kdeglobals.value(QStringLiteral("KDE")).value(QStringLiteral("widgetStyle"));
    const bool nextUnion = widgetStyle.compare(QStringLiteral("Union"), Qt::CaseInsensitive) == 0;

    QColor accent = parseAccentColor(kdeglobals.value(QStringLiteral("General")).value(QStringLiteral("AccentColor")));
    if (!accent.isValid()) {
        accent = parseAccentColor(kdeglobals.value(QStringLiteral("Colors:Selection")).value(QStringLiteral("DecorationFocus")));
    }
    if (!accent.isValid()) {
        accent = NoxForgePalette::accent(obsidian);
    }
    const QString nextAccentHex = accent.name(QColor::HexRgb).toUpper();
    const QString nextAccentKey = accentKeyForHex(nextAccentHex);

    const QString decoLib = kwinrc.value(QStringLiteral("org.kde.kdecoration2")).value(QStringLiteral("library"));
    const QString nextDecoMode = decoLib.contains(QStringLiteral("aurorae"), Qt::CaseInsensitive)
        ? QStringLiteral("aurorae")
        : QStringLiteral("kdecoration3");

    QString nextOpacity = QStringLiteral("default");
    QStringList nextPresets;
    QFile prefsFile(cfg + QStringLiteral("/noxforge/preferences.json"));
    if (prefsFile.open(QIODevice::ReadOnly)) {
        const QJsonDocument doc = QJsonDocument::fromJson(prefsFile.readAll());
        if (doc.isObject()) {
            const QJsonObject obj = doc.object();
            const QString op = obj.value(QStringLiteral("opacityPreset")).toString();
            if (!op.isEmpty()) {
                nextOpacity = op;
            }
            const QJsonObject presetsObj = obj.value(QStringLiteral("presets")).toObject();
            nextPresets = presetsObj.keys();
            nextPresets.sort();
        }
    }

    const bool changed = (nextProfile != m_activeProfile) || (nextAccentHex != m_activeAccentHex)
        || (nextAccentKey != m_activeAccentKey) || (nextDecoMode != m_decorationMode)
        || (nextUnion != m_unionEnabled) || (nextOpacity != m_opacityPreset)
        || (nextPresets != m_presetNames);

    m_activeProfile = nextProfile;
    m_activeAccentHex = nextAccentHex;
    m_activeAccentKey = nextAccentKey;
    m_decorationMode = nextDecoMode;
    m_unionEnabled = nextUnion;
    m_opacityPreset = nextOpacity;
    m_presetNames = nextPresets;

    if (changed) {
        Q_EMIT stateChanged();
    }
}

bool AppletBackend::isAllowedAction(const QString &action, const QStringList &args, QString *reason)
{
    auto fail = [&](const QString &msg) {
        if (reason) {
            *reason = msg;
        }
        return false;
    };

    static const QRegularExpression kHexRe(QStringLiteral("^#[0-9A-Fa-f]{6}$"));
    static const QRegularExpression kPresetNameRe(QStringLiteral("^[A-Za-z0-9_.-]{1,64}$"));

    if (action == QStringLiteral("switch")) {
        if (args.size() == 1 && (args[0] == QStringLiteral("graphite") || args[0] == QStringLiteral("obsidian"))) {
            return true;
        }
        return fail(QStringLiteral("switch requires exactly one profile: graphite or obsidian"));
    }
    if (action == QStringLiteral("accent")) {
        static const QStringList kPresets = {
            QStringLiteral("lime"), QStringLiteral("cyan"), QStringLiteral("violet"),
            QStringLiteral("amber"), QStringLiteral("crimson"), QStringLiteral("ice"),
            QStringLiteral("system"),
        };
        if (args.size() == 1 && kPresets.contains(args[0])) {
            return true;
        }
        if (args.size() == 2 && args[0] == QStringLiteral("custom") && kHexRe.match(args[1]).hasMatch()) {
            return true;
        }
        return fail(QStringLiteral("accent requires a Forge preset or custom #RRGGBB"));
    }
    if (action == QStringLiteral("opacity")) {
        static const QStringList kOpPresets = {
            QStringLiteral("solid"), QStringLiteral("default"), QStringLiteral("frost"),
            QStringLiteral("glass"), QStringLiteral("ultra"),
        };
        if (args.size() == 2 && args[0] == QStringLiteral("--preset") && kOpPresets.contains(args[1])) {
            return true;
        }
        return fail(QStringLiteral("opacity requires --preset <solid|default|frost|glass|ultra>"));
    }
    if (action == QStringLiteral("decoration")) {
        if (args.size() == 2 && args[0] == QStringLiteral("--mode")
            && (args[1] == QStringLiteral("kdecoration") || args[1] == QStringLiteral("aurorae"))) {
            return true;
        }
        return fail(QStringLiteral("decoration requires --mode <kdecoration|aurorae>"));
    }
    if (action == QStringLiteral("union")) {
        if (args.size() == 1 && (args[0] == QStringLiteral("--enable") || args[0] == QStringLiteral("--disable"))) {
            return true;
        }
        return fail(QStringLiteral("union requires --enable or --disable"));
    }
    if (action == QStringLiteral("preset")) {
        if (args.size() == 2 && args[0] == QStringLiteral("apply") && kPresetNameRe.match(args[1]).hasMatch()) {
            return true;
        }
        return fail(QStringLiteral("preset requires apply <safe-name>"));
    }
    if (action == QStringLiteral("repair")) {
        if (args.isEmpty() || (args.size() == 1 && args[0] == QStringLiteral("--dry-run"))) {
            return true;
        }
        return fail(QStringLiteral("repair accepts no extra arguments beyond --dry-run"));
    }
    if (action == QStringLiteral("doctor") || action == QStringLiteral("gui")) {
        if (args.isEmpty()) {
            return true;
        }
        return fail(QStringLiteral("doctor/gui accepts no arguments"));
    }

    return fail(QStringLiteral("disallowed action: ") + action);
}

void AppletBackend::setBusy(bool value)
{
    if (m_busy == value) {
        return;
    }
    m_busy = value;
    Q_EMIT busyChanged();
}

void AppletBackend::setLastError(const QString &message)
{
    if (m_lastError == message) {
        return;
    }
    m_lastError = message;
    Q_EMIT lastErrorChanged();
}

bool AppletBackend::runAction(const QString &action, const QStringList &args)
{
    QString reason;
    if (!isAllowedAction(action, args, &reason)) {
        setLastError(reason);
        return false;
    }

    if (action == QStringLiteral("gui")) {
        const bool launched = QProcess::startDetached(m_ctlExecutable, {QStringLiteral("gui")});
        if (!launched) {
            setLastError(QStringLiteral("Failed to launch NoxForge Control Center"));
        }
        return launched;
    }

    if (m_busy) {
        setLastError(QStringLiteral("Another NoxForge operation is already in progress"));
        return false;
    }

    setLastError(QString());
    setBusy(true);
    m_currentAction = action;

    if (m_process) {
        m_process->deleteLater();
        m_process = nullptr;
    }

    m_process = new QProcess(this);
    connect(m_process, &QProcess::finished, this, &AppletBackend::handleProcessFinished);
    connect(m_process, &QProcess::errorOccurred, this, [this](QProcess::ProcessError) {
        if (!m_process) {
            return;
        }
        m_timeoutTimer.stop();
        const QString err = m_process->errorString();
        const QString act = m_currentAction;
        setBusy(false);
        setLastError(err);
        Q_EMIT actionFinished(act, false, err);
    });

    QString program = m_ctlExecutable;
    QStringList fullArgs;
    if (action == QStringLiteral("doctor")) {
        program = m_doctorExecutable;
        fullArgs = {QStringLiteral("--json")};
        m_timeoutTimer.start(15000);
    } else {
        fullArgs << action << args << QStringLiteral("--json");
        m_timeoutTimer.start(30000);
    }

    m_process->start(program, fullArgs);
    return true;
}

void AppletBackend::handleProcessFinished(int exitCode, QProcess::ExitStatus exitStatus)
{
    m_timeoutTimer.stop();
    if (!m_process) {
        setBusy(false);
        return;
    }

    const QString stdoutText = QString::fromUtf8(m_process->readAllStandardOutput());
    const QString stderrText = QString::fromUtf8(m_process->readAllStandardError());
    const QString act = m_currentAction;

    bool ok = (exitStatus == QProcess::NormalExit && exitCode == 0);
    if (act == QStringLiteral("doctor")) {
        const QJsonDocument doc = QJsonDocument::fromJson(stdoutText.toUtf8());
        if (doc.isObject()) {
            const QJsonObject obj = doc.object();
            m_doctorStatus = obj.value(QStringLiteral("status")).toString(QStringLiteral("unknown"));
            m_doctorIssueCount = static_cast<int>(obj.value(QStringLiteral("issues")).toArray().size());
            ok = true;
            Q_EMIT stateChanged();
        }
    }

    setBusy(false);
    if (!ok) {
        setLastError(stderrText.isEmpty() ? stdoutText.trimmed() : stderrText.trimmed());
    }
    reloadState();
    Q_EMIT actionFinished(act, ok, ok ? stdoutText : m_lastError);
}

void AppletBackend::handleProcessTimeout()
{
    if (m_process && m_process->state() != QProcess::NotRunning) {
        m_process->kill();
    }
    const QString act = m_currentAction;
    setBusy(false);
    setLastError(QStringLiteral("Operation timed out: ") + act);
    Q_EMIT actionFinished(act, false, m_lastError);
}

bool AppletBackend::switchProfile(const QString &profile)
{
    return runAction(QStringLiteral("switch"), {profile});
}

bool AppletBackend::setAccent(const QString &accentKey)
{
    return runAction(QStringLiteral("accent"), {accentKey});
}

bool AppletBackend::setOpacityPreset(const QString &preset)
{
    return runAction(QStringLiteral("opacity"), {QStringLiteral("--preset"), preset});
}

bool AppletBackend::setDecorationMode(const QString &mode)
{
    return runAction(QStringLiteral("decoration"), {QStringLiteral("--mode"), mode});
}

bool AppletBackend::setUnionEnabled(bool enabled)
{
    return runAction(QStringLiteral("union"), {enabled ? QStringLiteral("--enable") : QStringLiteral("--disable")});
}

bool AppletBackend::applyNamedPreset(const QString &name)
{
    return runAction(QStringLiteral("preset"), {QStringLiteral("apply"), name});
}

bool AppletBackend::runSafeRepair(bool dryRun)
{
    return runAction(QStringLiteral("repair"), dryRun ? QStringList{QStringLiteral("--dry-run")} : QStringList{});
}

bool AppletBackend::refreshDoctor()
{
    return runAction(QStringLiteral("doctor"));
}

bool AppletBackend::openControlCenter()
{
    return runAction(QStringLiteral("gui"));
}

} // namespace NoxForge
