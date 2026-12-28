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
#include <QJsonParseError>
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
QString sanitizeErrorText(const QString &raw)
{
    const QString trimmed = raw.trimmed();
    if (trimmed.isEmpty()) {
        return QString();
    }

    const QStringList lines = trimmed.split(QLatin1Char('\n'), Qt::SkipEmptyParts);
    QString picked;
    // Prefer explicit CLI error lines over argparse usage blocks.
    for (int i = lines.size() - 1; i >= 0; --i) {
        const QString line = lines.at(i).trimmed();
        if (line.contains(QStringLiteral("error:"), Qt::CaseInsensitive)
            || line.startsWith(QStringLiteral("[NoxForge Error]"), Qt::CaseInsensitive)) {
            picked = line;
            break;
        }
    }
    if (picked.isEmpty()) {
        for (const QString &rawLine : lines) {
            const QString line = rawLine.trimmed();
            if (line.startsWith(QStringLiteral("usage:"), Qt::CaseInsensitive)) {
                continue;
            }
            if (!line.isEmpty()) {
                picked = line;
                break;
            }
        }
    }
    if (picked.isEmpty()) {
        picked = lines.first().trimmed();
    }

    picked = picked.simplified();
    constexpr int kMaxLen = 180;
    if (picked.size() > kMaxLen) {
        picked = picked.left(kMaxLen - 1).trimmed() + QChar(0x2026);
    }
    return picked;
}

int countActionableIssues(const QJsonArray &issues)
{
    int count = 0;
    for (const QJsonValue &entry : issues) {
        if (!entry.isObject()) {
            ++count;
            continue;
        }
        const QString severity = entry.toObject().value(QStringLiteral("severity")).toString().trimmed().toLower();
        if (severity != QStringLiteral("info")) {
            ++count;
        }
    }
    return count;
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

    m_reloadDebounceTimer.setSingleShot(true);
    m_reloadDebounceTimer.setInterval(40);
    connect(&m_reloadDebounceTimer, &QTimer::timeout, this, [this]() {
        if (hasWatchedFilesChanged()) {
            reloadState();
        }
        ensureWatchedPaths();
    });

    connect(&m_watcher, &QFileSystemWatcher::fileChanged, this, [this](const QString &) {
        m_reloadDebounceTimer.start();
    });
    connect(&m_watcher, &QFileSystemWatcher::directoryChanged, this, [this](const QString &) {
        m_reloadDebounceTimer.start();
    });

    hasWatchedFilesChanged();
    reloadState();
    ensureWatchedPaths();

    // Populate initial Doctor health automatically in live Plasma sessions without blocking startup.
    if (m_configDirOverride.isEmpty() && qEnvironmentVariableIntValue("NOXFORGE_APPLET_NO_AUTO_DOCTOR") == 0) {
        QTimer::singleShot(0, this, [this]() {
            if (!m_busy && m_doctorStatus == QStringLiteral("unknown")) {
                const bool docExists = QFileInfo(m_doctorExecutable).isExecutable()
                    || !QStandardPaths::findExecutable(m_doctorExecutable).isEmpty();
                if (docExists) {
                    refreshDoctor();
                }
            }
        });
    }
}

AppletBackend::~AppletBackend()
{
    m_timeoutTimer.stop();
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
        QStringLiteral("/usr/local/bin/") + name,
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

bool AppletBackend::hasWatchedFilesChanged()
{
    const QString cfg = effectiveConfigDir();
    const QStringList files = {
        cfg + QStringLiteral("/kdeglobals"),
        cfg + QStringLiteral("/kwinrc"),
        cfg + QStringLiteral("/noxforge/preferences.json"),
    };
    bool changed = false;
    for (const QString &file : files) {
        const QFileInfo info(file);
        const QPair<QDateTime, qint64> stat = info.exists()
            ? QPair<QDateTime, qint64>(info.lastModified(), info.size())
            : QPair<QDateTime, qint64>(QDateTime(), -1);
        if (!m_watchedStats.contains(file) || m_watchedStats.value(file) != stat) {
            m_watchedStats.insert(file, stat);
            changed = true;
        }
    }
    return changed;
}

void AppletBackend::ensureWatchedPaths()
{
    const QString cfg = effectiveConfigDir();
    const QString nfDir = cfg + QStringLiteral("/noxforge");
    for (const QString &dir : {cfg, nfDir}) {
        if (QFileInfo::exists(dir)) {
            if (!m_watcher.directories().contains(dir)) {
                m_watcher.addPath(dir);
            }
        } else {
            QDir probe(dir);
            while (!probe.exists() && probe.cdUp()) {
            }
            const QString ancestor = probe.absolutePath();
            if (!ancestor.isEmpty() && QFileInfo::exists(ancestor) && !m_watcher.directories().contains(ancestor)) {
                m_watcher.addPath(ancestor);
            }
        }
    }
    const QStringList files = {
        cfg + QStringLiteral("/kdeglobals"),
        cfg + QStringLiteral("/kwinrc"),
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

    const QString decoLib = kwinrc.value(QStringLiteral("org.kde.kdecoration2")).value(QStringLiteral("library")).trimmed();
    QString nextDecoMode = QStringLiteral("other");
    if (decoLib.compare(QStringLiteral("io.github.loofiboss.noxforge"), Qt::CaseInsensitive) == 0) {
        nextDecoMode = QStringLiteral("kdecoration3");
    } else if (decoLib.contains(QStringLiteral("aurorae"), Qt::CaseInsensitive)) {
        nextDecoMode = QStringLiteral("aurorae");
    }

    QString nextOpacity = QStringLiteral("default");
    QStringList nextPresets;
    const QString prefsPath = cfg + QStringLiteral("/noxforge/preferences.json");
    QFile prefsFile(prefsPath);
    if (prefsFile.open(QIODevice::ReadOnly)) {
        const QByteArray rawPrefs = prefsFile.readAll();
        if (rawPrefs.trimmed().isEmpty()) {
            // Preserve previous state during non-atomic truncate-then-write windows.
            nextOpacity = m_opacityPreset;
            nextPresets = m_presetNames;
        } else {
            QJsonParseError parseErr;
            const QJsonDocument doc = QJsonDocument::fromJson(rawPrefs, &parseErr);
            if (parseErr.error == QJsonParseError::NoError && doc.isObject()) {
                const QJsonObject obj = doc.object();
                const QString op = obj.value(QStringLiteral("opacityPreset")).toString().trimmed().toLower();
                if (!op.isEmpty()) {
                    nextOpacity = (op == QStringLiteral("original")) ? QStringLiteral("default") : op;
                }
                const QJsonObject presetsObj = obj.value(QStringLiteral("presets")).toObject();
                nextPresets = presetsObj.keys();
                nextPresets.sort();
            } else {
                nextOpacity = m_opacityPreset;
                nextPresets = m_presetNames;
            }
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
    static const QRegularExpression kPresetNameRe(QStringLiteral("^[A-Za-z0-9_.][A-Za-z0-9_.-]{0,63}$"));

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
            QStringLiteral("solid"), QStringLiteral("default"), QStringLiteral("original"),
            QStringLiteral("frost"), QStringLiteral("glass"), QStringLiteral("ultra"),
        };
        if (args.size() == 2 && args[0] == QStringLiteral("--preset") && kOpPresets.contains(args[1])) {
            return true;
        }
        return fail(QStringLiteral("opacity requires --preset <solid|default|original|frost|glass|ultra>"));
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

void AppletBackend::detachProcess()
{
    if (!m_process) {
        return;
    }
    m_process->disconnect(this);
    m_process->deleteLater();
    m_process = nullptr;
}

void AppletBackend::settleAction(const QString &action, bool ok, const QString &payloadOrError)
{
    if (m_actionSettled) {
        return;
    }
    m_actionSettled = true;
    m_timeoutTimer.stop();
    setBusy(false);
    if (!ok) {
        setLastError(payloadOrError);
    }
    reloadState();
    Q_EMIT actionFinished(action, ok, ok ? payloadOrError : m_lastError);
}

bool AppletBackend::runAction(const QString &action, const QStringList &args)
{
    QString reason;
    if (!isAllowedAction(action, args, &reason)) {
        setLastError(reason);
        return false;
    }

    if (action == QStringLiteral("gui")) {
        const bool exists = QFileInfo(m_ctlExecutable).isExecutable()
            || !QStandardPaths::findExecutable(m_ctlExecutable).isEmpty();
        const bool launched = exists && QProcess::startDetached(m_ctlExecutable, {QStringLiteral("gui")});
        if (!launched) {
            setLastError(QStringLiteral("Failed to launch NoxForge Control Center"));
        } else {
            setLastError(QString());
        }
        return launched;
    }

    if (m_busy) {
        setLastError(QStringLiteral("Another NoxForge operation is already in progress"));
        return false;
    }

    setLastError(QString());
    setBusy(true);
    m_actionSettled = false;
    m_currentAction = action;

    detachProcess();

    QProcess *proc = new QProcess(this);
    m_process = proc;
    connect(proc, &QProcess::finished, this, [this, proc](int exitCode, QProcess::ExitStatus exitStatus) {
        if (proc != m_process || m_actionSettled) {
            return;
        }
        handleProcessFinished(exitCode, exitStatus);
    });
    connect(proc, &QProcess::errorOccurred, this, [this, proc](QProcess::ProcessError errCode) {
        if (proc != m_process || m_actionSettled) {
            return;
        }
        // Crashed processes also emit finished(..., CrashExit); handle them solely in handleProcessFinished.
        if (errCode == QProcess::Crashed) {
            return;
        }
        const QString err = proc->errorString();
        const QString act = m_currentAction;
        detachProcess();
        settleAction(act, false, err);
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

    proc->start(program, fullArgs);
    return !m_actionSettled || m_lastError.isEmpty();
}

void AppletBackend::handleProcessFinished(int exitCode, QProcess::ExitStatus exitStatus)
{
    m_timeoutTimer.stop();
    if (!m_process || m_actionSettled) {
        setBusy(false);
        return;
    }

    const QString stdoutText = QString::fromUtf8(m_process->readAllStandardOutput());
    const QString stderrText = QString::fromUtf8(m_process->readAllStandardError());
    const QString act = m_currentAction;
    detachProcess();

    bool ok = (exitStatus == QProcess::NormalExit && exitCode == 0);
    QString errorMessage;

    if (act == QStringLiteral("doctor")) {
        QJsonParseError parseErr;
        const QJsonDocument doc = QJsonDocument::fromJson(stdoutText.toUtf8(), &parseErr);
        if (parseErr.error == QJsonParseError::NoError && doc.isObject()) {
            const QJsonObject obj = doc.object();
            const QJsonValue statusVal = obj.value(QStringLiteral("status"));
            if (statusVal.isString() && !statusVal.toString().isEmpty()) {
                m_doctorStatus = statusVal.toString();
                m_doctorIssueCount = countActionableIssues(obj.value(QStringLiteral("issues")).toArray());
                ok = true;
                Q_EMIT stateChanged();
            } else {
                ok = false;
                errorMessage = obj.value(QStringLiteral("error")).toString(
                    QStringLiteral("Doctor returned JSON without status"));
            }
        } else {
            ok = false;
            errorMessage = stderrText.trimmed().isEmpty()
                ? QStringLiteral("Invalid Doctor JSON output")
                : stderrText.trimmed();
        }
    }

    if (!ok && errorMessage.isEmpty()) {
        if (!stderrText.trimmed().isEmpty()) {
            errorMessage = sanitizeErrorText(stderrText);
        } else {
            QJsonParseError parseErr;
            const QJsonDocument errDoc = QJsonDocument::fromJson(stdoutText.toUtf8(), &parseErr);
            if (parseErr.error == QJsonParseError::NoError && errDoc.isObject()) {
                const QJsonObject obj = errDoc.object();
                errorMessage = obj.value(QStringLiteral("error")).toString();
                if (errorMessage.isEmpty()) {
                    errorMessage = obj.value(QStringLiteral("message")).toString();
                }
            }
            if (errorMessage.isEmpty()) {
                errorMessage = stdoutText.trimmed().isEmpty()
                    ? QStringLiteral("Operation failed (exit %1)").arg(exitCode)
                    : sanitizeErrorText(stdoutText);
            }
        }
    } else if (!ok) {
        errorMessage = sanitizeErrorText(errorMessage);
    }

    settleAction(act, ok, ok ? stdoutText : errorMessage);
}

void AppletBackend::handleProcessTimeout()
{
    if (m_actionSettled) {
        return;
    }
    const QString act = m_currentAction;
    if (QProcess *proc = m_process) {
        m_process = nullptr;
        proc->disconnect(this);
        if (proc->state() == QProcess::NotRunning) {
            proc->deleteLater();
        } else {
            // Defer deletion until the killed child is reaped so ~QProcess never blocks Plasma Shell.
            connect(proc, &QProcess::finished, proc, &QObject::deleteLater);
            QTimer::singleShot(2000, proc, &QObject::deleteLater);
            proc->kill();
        }
    }
    settleAction(act, false, QStringLiteral("Operation timed out: ") + act);
}

bool AppletBackend::switchProfile(const QString &profile)
{
    return runAction(QStringLiteral("switch"), {profile});
}

bool AppletBackend::setAccent(const QString &accentKey)
{
    const QString trimmed = accentKey.trimmed();
    if (trimmed.startsWith(QLatin1Char('#'))) {
        return runAction(QStringLiteral("accent"), {QStringLiteral("custom"), trimmed});
    }
    return runAction(QStringLiteral("accent"), {trimmed});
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

void AppletBackend::clearError()
{
    setLastError(QString());
}

} // namespace NoxForge
