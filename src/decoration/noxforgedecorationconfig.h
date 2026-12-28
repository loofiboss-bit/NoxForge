// SPDX-License-Identifier: MIT
#pragma once

#include "noxforgepalette.h"

#include <QColor>
#include <QDateTime>
#include <QFileSystemWatcher>
#include <QMarginsF>
#include <QObject>
#include <QString>

namespace NoxForge
{

enum class DecorationBorderMode {
    None,
    Tiny,
    Normal,
    Large,
};

struct DecorationMetrics {
    qreal titlebarHeight = 28.0;
    qreal borderWidth = 1.0;
    qreal cornerRadiusTop = 6.0;
    qreal cornerRadiusBottom = 4.0;
    qreal forgeNotchPx = 4.0;
    qreal accentRailWidth = 16.0;
    qreal accentRailHeight = 2.0;
    QMarginsF borders;
    QMarginsF resizeOnlyBorders;
    bool opaque = true;
};

struct DecorationResolvedColors {
    bool obsidian = false;
    QColor titlebarActive;
    QColor titlebarInactive;
    QColor borderActive;
    QColor borderInactive;
    QColor edgeHighlight;
    QColor textActive;
    QColor textInactive;
    QColor accent;
    QColor buttonHover;
    QColor buttonPressed;
    QColor closeDanger;
    QColor shadowColor;
};

class DecorationConfig : public QObject
{
    Q_OBJECT

public:
    explicit DecorationConfig(const QString &themeName = QString(),
                              const QString &configDirOverride = QString(),
                              QObject *parent = nullptr);
    ~DecorationConfig() override = default;

    void reload();

    QString themeName() const { return m_themeName; }
    void setThemeName(const QString &themeName);

    DecorationBorderMode borderMode() const { return m_borderMode; }
    int titlebarOpacity() const { return m_titlebarOpacity; }
    bool forgeNotchEnabled() const { return m_forgeNotchEnabled; }
    bool accentRailEnabled() const { return m_accentRailEnabled; }
    int shadowStrength() const { return m_shadowStrength; }
    bool reducedMotion() const { return m_reducedMotion; }
    qreal motionScale() const { return m_motionScale; }
    bool isObsidian() const { return m_obsidian; }
    QColor accentColor() const { return m_accentColor; }

    DecorationResolvedColors resolveColors() const;

    static DecorationMetrics computeMetrics(qreal fontHeight,
                                            DecorationBorderMode mode,
                                            bool maximized,
                                            Qt::Edges adjacentEdges,
                                            bool resizeable,
                                            int titlebarOpacity,
                                            qreal scale = 1.0,
                                            bool shaded = false);

    static DecorationBorderMode parseBorderMode(const QString &value);
    static QColor parseColorValue(const QString &raw);
    static QColor parseColorVariant(const QVariant &value);

Q_SIGNALS:
    void configChanged();

private:
    void ensureWatchedPaths();
    bool hasWatchedFilesChanged();
    QString effectiveConfigDir() const;

    QString m_themeName;
    QString m_configDirOverride;
    QFileSystemWatcher m_watcher;
    QDateTime m_noxrcMtime;
    qint64 m_noxrcSize = -1;
    QDateTime m_kdeglobalsMtime;
    qint64 m_kdeglobalsSize = -1;

    DecorationBorderMode m_borderMode = DecorationBorderMode::Tiny;
    int m_titlebarOpacity = 100;
    bool m_forgeNotchEnabled = true;
    bool m_accentRailEnabled = false;
    int m_shadowStrength = 70;
    bool m_reducedMotion = false;
    qreal m_motionScale = 1.0;
    bool m_obsidian = false;
    QColor m_accentColor;
    DecorationResolvedColors m_cachedColors;
};

} // namespace NoxForge
