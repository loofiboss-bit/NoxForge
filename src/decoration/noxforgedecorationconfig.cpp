// SPDX-License-Identifier: MIT
#include "noxforgedecorationconfig.h"

#include <kdecoration3/scalehelpers.h>

#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QHash>
#include <QStandardPaths>
#include <QTextStream>
#include <QtGlobal>

#include <algorithm>
#include <cmath>

namespace NoxForge
{

namespace
{
constexpr qreal kMinTitlebarHeight = 28.0;
constexpr qreal kForgeNotchPx = 4.0;
constexpr qreal kAccentRailWidth = 16.0;
constexpr qreal kAccentRailHeight = 2.0;
constexpr qreal kResizeOnlyMargin = 4.0;

QHash<QString, QHash<QString, QString>> readKdeIni(const QString &path)
{
    QHash<QString, QHash<QString, QString>> groups;
    QFile file(path);
    if (!file.open(QIODevice::ReadOnly | QIODevice::Text)) {
        return groups;
    }
    QString currentGroup;
    QTextStream in(&file);
    while (!in.atEnd()) {
        const QString line = in.readLine().trimmed();
        if (line.isEmpty() || line.startsWith(QLatin1Char('#')) || line.startsWith(QLatin1Char(';'))) {
            continue;
        }
        if (line.startsWith(QLatin1Char('[')) && line.endsWith(QLatin1Char(']'))) {
            currentGroup = line.mid(1, line.size() - 2).trimmed();
            continue;
        }
        const qsizetype eq = line.indexOf(QLatin1Char('='));
        if (eq > 0) {
            const QString key = line.left(eq).trimmed();
            const QString val = line.mid(eq + 1).trimmed();
            groups[currentGroup].insert(key, val);
        }
    }
    return groups;
}

bool parseBool(const QString &raw, bool fallback)
{
    const QString lowered = raw.trimmed().toLower();
    if (lowered == QStringLiteral("true") || lowered == QStringLiteral("1") || lowered == QStringLiteral("yes")) {
        return true;
    }
    if (lowered == QStringLiteral("false") || lowered == QStringLiteral("0") || lowered == QStringLiteral("no")) {
        return false;
    }
    return fallback;
}
} // namespace

DecorationConfig::DecorationConfig(const QString &themeName,
                                   const QString &configDirOverride,
                                   QObject *parent)
    : QObject(parent)
    , m_themeName(themeName)
    , m_configDirOverride(configDirOverride)
{
    connect(&m_watcher, &QFileSystemWatcher::fileChanged, this, [this](const QString &) {
        if (hasWatchedFilesChanged()) {
            reload();
        }
        ensureWatchedPaths();
    });
    connect(&m_watcher, &QFileSystemWatcher::directoryChanged, this, [this](const QString &) {
        if (hasWatchedFilesChanged()) {
            reload();
        }
        ensureWatchedPaths();
    });

    hasWatchedFilesChanged();
    reload();
    ensureWatchedPaths();
}

void DecorationConfig::setThemeName(const QString &themeName)
{
    if (m_themeName == themeName) {
        return;
    }
    m_themeName = themeName;
    reload();
}

QString DecorationConfig::effectiveConfigDir() const
{
    if (!m_configDirOverride.isEmpty()) {
        return m_configDirOverride;
    }
    const QString xdg = qEnvironmentVariable("XDG_CONFIG_HOME");
    if (!xdg.isEmpty()) {
        return xdg;
    }
    const QString standard = QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation);
    return standard.isEmpty() ? (QDir::homePath() + QStringLiteral("/.config")) : standard;
}

bool DecorationConfig::hasWatchedFilesChanged()
{
    const QString dirPath = effectiveConfigDir();
    const QFileInfo noxInfo(dirPath + QStringLiteral("/noxforgerc"));
    const QFileInfo kdeInfo(dirPath + QStringLiteral("/kdeglobals"));

    const QDateTime nextNoxMtime = noxInfo.exists() ? noxInfo.lastModified() : QDateTime();
    const qint64 nextNoxSize = noxInfo.exists() ? noxInfo.size() : -1;
    const QDateTime nextKdeMtime = kdeInfo.exists() ? kdeInfo.lastModified() : QDateTime();
    const qint64 nextKdeSize = kdeInfo.exists() ? kdeInfo.size() : -1;

    const bool changed = (nextNoxMtime != m_noxrcMtime) || (nextNoxSize != m_noxrcSize)
        || (nextKdeMtime != m_kdeglobalsMtime) || (nextKdeSize != m_kdeglobalsSize);

    m_noxrcMtime = nextNoxMtime;
    m_noxrcSize = nextNoxSize;
    m_kdeglobalsMtime = nextKdeMtime;
    m_kdeglobalsSize = nextKdeSize;
    return changed;
}

void DecorationConfig::ensureWatchedPaths()
{
    const QString dirPath = effectiveConfigDir();
    if (QFileInfo::exists(dirPath)) {
        if (!m_watcher.directories().contains(dirPath)) {
            m_watcher.addPath(dirPath);
        }
    } else {
        QDir probe(dirPath);
        while (!probe.exists() && probe.cdUp()) {
        }
        const QString ancestor = probe.absolutePath();
        if (!ancestor.isEmpty() && QFileInfo::exists(ancestor) && !m_watcher.directories().contains(ancestor)) {
            m_watcher.addPath(ancestor);
        }
    }
    const QStringList files = {
        dirPath + QStringLiteral("/noxforgerc"),
        dirPath + QStringLiteral("/kdeglobals"),
    };
    for (const QString &filePath : files) {
        if (QFileInfo::exists(filePath) && !m_watcher.files().contains(filePath)) {
            m_watcher.addPath(filePath);
        }
    }
}

DecorationBorderMode DecorationConfig::parseBorderMode(const QString &value)
{
    const QString lowered = value.trimmed().toLower();
    if (lowered == QStringLiteral("none")) {
        return DecorationBorderMode::None;
    }
    if (lowered == QStringLiteral("normal")) {
        return DecorationBorderMode::Normal;
    }
    if (lowered == QStringLiteral("large")) {
        return DecorationBorderMode::Large;
    }
    return DecorationBorderMode::Tiny;
}

QColor DecorationConfig::parseColorValue(const QString &raw)
{
    const QString trimmed = raw.trimmed();
    if (trimmed.isEmpty()) {
        return {};
    }
    if (trimmed.startsWith(QLatin1Char('#'))) {
        const QColor hexColor(trimmed);
        return hexColor.isValid() ? hexColor : QColor();
    }
    const QStringList parts = trimmed.split(QLatin1Char(','), Qt::SkipEmptyParts);
    if (parts.size() >= 3) {
        bool okR = false;
        bool okG = false;
        bool okB = false;
        const int r = parts[0].trimmed().toInt(&okR);
        const int g = parts[1].trimmed().toInt(&okG);
        const int b = parts[2].trimmed().toInt(&okB);
        if (okR && okG && okB && r >= 0 && r <= 255 && g >= 0 && g <= 255 && b >= 0 && b <= 255) {
            return QColor(r, g, b);
        }
    }
    const QColor named(trimmed);
    return named.isValid() ? named : QColor();
}

QColor DecorationConfig::parseColorVariant(const QVariant &value)
{
    if (!value.isValid()) {
        return {};
    }
    if (value.typeId() == QMetaType::QStringList) {
        return parseColorValue(value.toStringList().join(QLatin1Char(',')));
    }
    return parseColorValue(value.toString());
}

void DecorationConfig::reload()
{
    const QString dirPath = effectiveConfigDir();
    const QString noxrcPath = dirPath + QStringLiteral("/noxforgerc");
    const QString kdeglobalsPath = dirPath + QStringLiteral("/kdeglobals");

    DecorationBorderMode nextBorderMode = DecorationBorderMode::Tiny;
    int nextOpacity = 100;
    bool nextNotch = true;
    bool nextRail = false;
    int nextShadow = 70;
    QString configuredVariant = QStringLiteral("auto");

    if (QFileInfo::exists(noxrcPath)) {
        const auto ini = readKdeIni(noxrcPath);
        const auto deco = ini.value(QStringLiteral("Decoration"));
        nextBorderMode = parseBorderMode(deco.value(QStringLiteral("BorderSize"), QStringLiteral("tiny")));
        bool okOp = false;
        const int parsedOp = deco.value(QStringLiteral("TitlebarOpacity"), QStringLiteral("100")).toInt(&okOp);
        nextOpacity = std::clamp(okOp ? parsedOp : 100, 45, 100);
        nextNotch = parseBool(deco.value(QStringLiteral("ForgeNotchEnabled")), true);
        nextRail = parseBool(deco.value(QStringLiteral("AccentRailEnabled")), false);
        bool okSh = false;
        const int parsedSh = deco.value(QStringLiteral("ShadowStrength"), QStringLiteral("70")).toInt(&okSh);
        nextShadow = std::clamp(okSh ? parsedSh : 70, 0, 100);
        configuredVariant = deco.value(QStringLiteral("Variant"), QStringLiteral("auto")).trimmed().toLower();
    }

    bool nextObsidian = false;
    const QString envMotion = qEnvironmentVariable("NOXFORGE_REDUCED_MOTION").trimmed().toLower();
    bool nextReducedMotion = (envMotion == QLatin1String("1") || envMotion == QLatin1String("true")
                              || envMotion == QLatin1String("yes") || envMotion == QLatin1String("on"));
    qreal nextMotionScale = nextReducedMotion ? 0.0 : 1.0;
    QColor nextAccent;

    const bool themeExplicitObsidian = m_themeName.contains(QStringLiteral("obsidian"), Qt::CaseInsensitive);
    if (themeExplicitObsidian) {
        nextObsidian = true;
    } else if (configuredVariant == QStringLiteral("obsidian")) {
        nextObsidian = true;
    } else if (configuredVariant == QStringLiteral("graphite")) {
        nextObsidian = false;
    }

    if (QFileInfo::exists(kdeglobalsPath)) {
        const auto ini = readKdeIni(kdeglobalsPath);
        const auto general = ini.value(QStringLiteral("General"));
        const QString colorScheme = general.value(QStringLiteral("ColorScheme"));
        // When Variant=auto and theme is not explicitly pinned to Obsidian (e.g. default "NoxForge" or empty),
        // follow kdeglobals[General]ColorScheme so Graphite <-> Obsidian switches apply live.
        if (configuredVariant == QStringLiteral("auto") && !themeExplicitObsidian) {
            nextObsidian = colorScheme.contains(QStringLiteral("obsidian"), Qt::CaseInsensitive);
        }

        const QString animFactorStr = ini.value(QStringLiteral("KDE")).value(QStringLiteral("AnimationDurationFactor"));
        if (!animFactorStr.isEmpty()) {
            bool ok = false;
            const double factor = animFactorStr.toDouble(&ok);
            if (ok) {
                if (factor <= 0.0) {
                    nextReducedMotion = true;
                    nextMotionScale = 0.0;
                } else if (!nextReducedMotion) {
                    nextMotionScale = std::clamp(factor, 0.0, 4.0);
                }
            }
        }

        const QStringList accentCandidates = {
            general.value(QStringLiteral("AccentColor")),
            ini.value(QStringLiteral("Colors:Selection")).value(QStringLiteral("DecorationFocus")),
            ini.value(QStringLiteral("Colors:View")).value(QStringLiteral("DecorationFocus")),
        };
        for (const QString &candidate : accentCandidates) {
            const QColor parsed = parseColorValue(candidate);
            if (parsed.isValid()) {
                nextAccent = parsed;
                break;
            }
        }
    }

    if (!nextAccent.isValid()) {
        nextAccent = NoxForgePalette::accent(nextObsidian);
    }

    const bool changed = (nextBorderMode != m_borderMode) || (nextOpacity != m_titlebarOpacity)
        || (nextNotch != m_forgeNotchEnabled) || (nextRail != m_accentRailEnabled)
        || (nextShadow != m_shadowStrength) || (nextReducedMotion != m_reducedMotion)
        || !qFuzzyCompare(nextMotionScale + 1.0, m_motionScale + 1.0)
        || (nextObsidian != m_obsidian) || (nextAccent != m_accentColor);

    m_borderMode = nextBorderMode;
    m_titlebarOpacity = nextOpacity;
    m_forgeNotchEnabled = nextNotch;
    m_accentRailEnabled = nextRail;
    m_shadowStrength = nextShadow;
    m_reducedMotion = nextReducedMotion;
    m_motionScale = nextMotionScale;
    m_obsidian = nextObsidian;
    m_accentColor = nextAccent;

    const auto pal = NoxForgePalette::palette(m_obsidian);
    DecorationResolvedColors colors;
    colors.obsidian = m_obsidian;
    colors.titlebarActive = pal.surfaceRaised;
    colors.titlebarInactive = pal.surfaceSunken;
    colors.borderActive = pal.border;
    colors.borderInactive = pal.outlineMuted;
    colors.edgeHighlight = pal.edgeHighlight;
    colors.textActive = pal.textPrimary;
    colors.textInactive = pal.textSecondary;
    colors.accent = m_accentColor.isValid() ? m_accentColor : pal.accent;
    colors.buttonHover = pal.surfaceHover;
    colors.buttonPressed = pal.surfaceSunken;
    colors.closeDanger = pal.negative;
    colors.shadowColor = m_obsidian ? QColor(0, 0, 0) : QColor(5, 7, 8);
    m_cachedColors = colors;

    if (changed) {
        Q_EMIT configChanged();
    }
}

DecorationResolvedColors DecorationConfig::resolveColors() const
{
    return m_cachedColors;
}

DecorationMetrics DecorationConfig::computeMetrics(qreal fontHeight,
                                                   DecorationBorderMode mode,
                                                   bool maximized,
                                                   Qt::Edges adjacentEdges,
                                                   bool resizeable,
                                                   int titlebarOpacity,
                                                   qreal scale,
                                                   bool shaded)
{
    DecorationMetrics m;
    const qreal safeScale = (scale > 0.0) ? scale : 1.0;
    const qreal rawTitleHeight = std::max(kMinTitlebarHeight, std::ceil(fontHeight) + 10.0);
    const qreal titleHeight = KDecoration3::snapToPixelGrid(rawTitleHeight, safeScale);
    m.titlebarHeight = titleHeight;
    m.forgeNotchPx = kForgeNotchPx;
    m.accentRailWidth = kAccentRailWidth;
    m.accentRailHeight = kAccentRailHeight;

    qreal baseBorder = 1.0;
    switch (mode) {
    case DecorationBorderMode::None:
        baseBorder = 0.0;
        break;
    case DecorationBorderMode::Tiny:
        baseBorder = 1.0;
        break;
    case DecorationBorderMode::Normal:
        baseBorder = 2.0;
        break;
    case DecorationBorderMode::Large:
        baseBorder = 4.0;
        break;
    }
    if (baseBorder > 0.0) {
        baseBorder = std::max(KDecoration3::pixelSize(safeScale),
                              KDecoration3::snapToPixelGrid(baseBorder, safeScale));
    }

    const bool flushLeft = maximized || shaded || adjacentEdges.testFlag(Qt::LeftEdge);
    const bool flushRight = maximized || shaded || adjacentEdges.testFlag(Qt::RightEdge);
    const bool flushBottom = maximized || shaded || adjacentEdges.testFlag(Qt::BottomEdge);
    const bool flushTop = maximized || adjacentEdges.testFlag(Qt::TopEdge);

    // Suppress KWin BorderOutline on maximized or tiled windows so flush edges never get an outline bleed.
    m.borderWidth = (maximized || adjacentEdges != Qt::Edges()) ? 0.0 : baseBorder;
    const qreal left = flushLeft ? 0.0 : baseBorder;
    const qreal right = flushRight ? 0.0 : baseBorder;
    const qreal bottom = flushBottom ? 0.0 : baseBorder;
    m.borders = QMarginsF(left, titleHeight, right, bottom);

    if (maximized || shaded || !resizeable) {
        m.resizeOnlyBorders = QMarginsF(0.0, 0.0, 0.0, 0.0);
    } else {
        m.resizeOnlyBorders = QMarginsF(
            flushLeft ? 0.0 : kResizeOnlyMargin,
            flushTop ? 0.0 : kResizeOnlyMargin,
            flushRight ? 0.0 : kResizeOnlyMargin,
            flushBottom ? 0.0 : kResizeOnlyMargin);
    }

    if (maximized || adjacentEdges != Qt::Edges()) {
        m.cornerRadiusTop = 0.0;
        m.cornerRadiusBottom = 0.0;
    } else {
        m.cornerRadiusTop = 6.0;
        m.cornerRadiusBottom = shaded ? 6.0 : 4.0;
    }

    // Per KDecoration3 contract, setOpaque(true) is only valid when there are no transparent corner cutouts
    // and the titlebar surface itself is fully opaque.
    m.opaque = (m.cornerRadiusTop <= 0.0 && m.cornerRadiusBottom <= 0.0)
        && (maximized || titlebarOpacity >= 100);
    return m;
}

} // namespace NoxForge
