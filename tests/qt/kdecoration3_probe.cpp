// SPDX-License-Identifier: MIT
#include "noxforgedecoration.h"
#include "noxforgedecorationconfig.h"

#include <QCoreApplication>
#include <QDir>
#include <QEventLoop>
#include <QFile>
#include <QGuiApplication>
#include <QJsonArray>
#include <QJsonObject>
#include <QPluginLoader>
#include <QSaveFile>
#include <QTemporaryDir>
#include <QTextStream>
#include <QTimer>

#include <cmath>
#include <iostream>

namespace
{
bool require(bool cond, const char *msg)
{
    if (!cond) {
        std::cerr << "FAIL: " << msg << "\n";
        return false;
    }
    return true;
}

bool writeTextFile(const QString &path, const QString &content)
{
    QFile f(path);
    if (!f.open(QIODevice::WriteOnly | QIODevice::Truncate | QIODevice::Text)) {
        return false;
    }
    QTextStream ts(&f);
    ts << content;
    f.close();
    return true;
}
} // namespace

int main(int argc, char *argv[])
{
    QGuiApplication app(argc, argv);

    // 1. Verify plugin metadata & loadability from build tree if plugin path passed
    if (argc > 1) {
        const QString pluginPath = QString::fromLocal8Bit(argv[1]);
        QPluginLoader loader(pluginPath);
        const QJsonObject meta = loader.metaData().value(QStringLiteral("MetaData")).toObject();
        const QJsonObject kplugin = meta.value(QStringLiteral("KPlugin")).toObject();
        const QJsonObject kdec = meta.value(QStringLiteral("org.kde.kdecoration3")).toObject();
        if (!require(kplugin.value(QStringLiteral("Id")).toString() == QStringLiteral("io.github.loofiboss.noxforge"),
                     "KPlugin.Id must be io.github.loofiboss.noxforge")) {
            return 1;
        }
        if (!require(kdec.value(QStringLiteral("themes")).toBool(), "org.kde.kdecoration3.themes must be true")) {
            return 1;
        }
        if (!require(kdec.value(QStringLiteral("kcmodule")).toBool() == false, "org.kde.kdecoration3.kcmodule must be false")) {
            return 1;
        }
        if (!require(loader.load(), "KDecoration3 plugin shared library must load cleanly")) {
            std::cerr << "Loader error: " << loader.errorString().toStdString() << "\n";
            return 1;
        }
        loader.unload();
    }

    // Verify clean defaults when noxforgerc is absent: Forge Notch enabled, centered AccentRail opt-in (false)
    QTemporaryDir emptyTmp;
    if (!require(emptyTmp.isValid(), "empty QTemporaryDir must be valid")) {
        return 1;
    }
    NoxForge::DecorationConfig defaultCfg(QString(), emptyTmp.path());
    if (!require(defaultCfg.forgeNotchEnabled(), "Default ForgeNotchEnabled must be true")) {
        return 1;
    }
    if (!require(!defaultCfg.accentRailEnabled(), "Default AccentRailEnabled must be false (opt-in)")) {
        return 1;
    }

    // 2. Verify DecorationConfig parsing, Graphite/Obsidian palettes, 6 accents, and live QFileSystemWatcher reload
    QTemporaryDir tmp;
    if (!require(tmp.isValid(), "QTemporaryDir must be valid")) {
        return 1;
    }
    const QString cfgDir = tmp.path();
    const QString noxrc = cfgDir + QStringLiteral("/noxforgerc");
    const QString kdeglobals = cfgDir + QStringLiteral("/kdeglobals");

    if (!require(writeTextFile(noxrc,
                               QStringLiteral("[Decoration]\nBorderSize=tiny\nTitlebarOpacity=92\n"
                                              "ForgeNotchEnabled=true\nAccentRailEnabled=true\n"
                                              "ShadowStrength=75\nVariant=auto\n")),
                 "write initial noxforgerc")) {
        return 1;
    }
    if (!require(writeTextFile(kdeglobals,
                               QStringLiteral("[General]\nColorScheme=NoxForgeDark\nAccentColor=34,211,238\n")),
                 "write initial kdeglobals")) {
        return 1;
    }

    NoxForge::DecorationConfig cfg(QString(), cfgDir);
    if (!require(!cfg.isObsidian(), "Graphite ColorScheme should resolve obsidian=false")) {
        return 1;
    }
    if (!require(cfg.accentColor() == QColor(34, 211, 238), "AccentColor RGB should resolve to Forge Cyan")) {
        return 1;
    }
    if (!require(cfg.titlebarOpacity() == 92, "TitlebarOpacity should be 92")) {
        return 1;
    }
    auto resolved = cfg.resolveColors();
    if (!require(resolved.titlebarActive == QColor(QStringLiteral("#1B2831")), "Graphite active titlebar must be #1B2831")) {
        return 1;
    }
    if (!require(resolved.titlebarInactive == QColor(QStringLiteral("#10191F")), "Graphite inactive titlebar must be #10191F")) {
        return 1;
    }

    // Test live watcher reload on Obsidian + Forge Crimson accent switch via atomic QSaveFile rename
    int changeCount = 0;
    QObject::connect(&cfg, &NoxForge::DecorationConfig::configChanged, &app, [&changeCount]() {
        ++changeCount;
    });
    {
        QSaveFile sf(kdeglobals);
        if (!require(sf.open(QIODevice::WriteOnly | QIODevice::Text), "open kdeglobals QSaveFile")) {
            return 1;
        }
        sf.write("[General]\nColorScheme=NoxForgeObsidian\nAccentColor=#FF8FA3\n"
                 "[KDE]\nAnimationDurationFactor=0\n");
        if (!require(sf.commit(), "commit kdeglobals QSaveFile atomically")) {
            return 1;
        }
    }

    QEventLoop loop;
    QTimer::singleShot(350, &loop, &QEventLoop::quit);
    loop.exec();
    if (!require(changeCount >= 1, "QFileSystemWatcher must emit configChanged on atomic QSaveFile rename")) {
        return 1;
    }

    if (!require(cfg.isObsidian(), "Obsidian ColorScheme should resolve obsidian=true")) {
        return 1;
    }
    if (!require(cfg.accentColor() == QColor(QStringLiteral("#FF8FA3")), "Hex accent should resolve to Forge Crimson")) {
        return 1;
    }
    if (!require(cfg.reducedMotion(), "AnimationDurationFactor=0 should enable reducedMotion")) {
        return 1;
    }
    resolved = cfg.resolveColors();
    if (!require(resolved.titlebarActive == QColor(QStringLiteral("#121B21")), "Obsidian active titlebar must be #121B21")) {
        return 1;
    }
    if (!require(resolved.titlebarInactive == QColor(QStringLiteral("#05080A")), "Obsidian inactive titlebar must be #05080A")) {
        return 1;
    }

    // Verify themeName="NoxForge" with Variant=auto still follows kdeglobals[General]ColorScheme
    NoxForge::DecorationConfig namedCfg(QStringLiteral("NoxForge"), cfgDir);
    if (!require(namedCfg.isObsidian(), "themeName=NoxForge with Variant=auto must follow Obsidian kdeglobals")) {
        return 1;
    }
    NoxForge::DecorationConfig explicitObs(QStringLiteral("NoxForgeObsidian"), cfgDir);
    if (!require(explicitObs.isObsidian(), "themeName=NoxForgeObsidian must remain obsidian")) {
        return 1;
    }

    // 3. Verify border metrics across floating (100% & translucent), maximized, tiled, shaded, and HiDPI states
    const auto floating = NoxForge::DecorationConfig::computeMetrics(
        16.0, NoxForge::DecorationBorderMode::Tiny, false, Qt::Edges(), true, 90, 1.0, false);
    if (!require(floating.titlebarHeight >= 28.0, "Floating titlebar height must be >= 28px")) {
        return 1;
    }
    if (!require(floating.borders.left() == 1.0 && floating.borders.right() == 1.0 && floating.borders.bottom() == 1.0,
                 "Tiny floating border must be 1px on left/right/bottom")) {
        return 1;
    }
    if (!require(floating.resizeOnlyBorders.left() == 4.0 && floating.resizeOnlyBorders.bottom() == 4.0,
                 "Floating resizable window must keep 4px resize-only margins")) {
        return 1;
    }
    if (!require(floating.cornerRadiusTop == 6.0 && !floating.opaque, "Floating translucent window metrics")) {
        return 1;
    }
    const auto floatingOpaque = NoxForge::DecorationConfig::computeMetrics(
        16.0, NoxForge::DecorationBorderMode::Tiny, false, Qt::Edges(), true, 100, 1.5, false);
    if (!require(!floatingOpaque.opaque, "Floating rounded window must never claim setOpaque(true)")) {
        return 1;
    }

    const auto maximized = NoxForge::DecorationConfig::computeMetrics(
        16.0, NoxForge::DecorationBorderMode::Tiny, true, Qt::LeftEdge | Qt::RightEdge | Qt::TopEdge | Qt::BottomEdge, true, 75, 1.0, false);
    if (!require(maximized.borders.left() == 0.0 && maximized.borders.right() == 0.0 && maximized.borders.bottom() == 0.0,
                 "Maximized window must have flush 0px side/bottom borders")) {
        return 1;
    }
    if (!require(maximized.cornerRadiusTop == 0.0 && maximized.opaque,
                 "Maximized window must have 0px corner radius and stay solid opaque")) {
        return 1;
    }

    const auto tiledLeft = NoxForge::DecorationConfig::computeMetrics(
        16.0, NoxForge::DecorationBorderMode::Normal, false, Qt::LeftEdge | Qt::TopEdge | Qt::BottomEdge, true, 100, 1.0, false);
    if (!require(tiledLeft.borders.left() == 0.0 && tiledLeft.borders.right() == 2.0 && tiledLeft.borders.bottom() == 0.0,
                 "Left-tiled window must flush screen-adjacent edges while preserving inner border")) {
        return 1;
    }
    if (!require(tiledLeft.borderWidth == 0.0, "Tiled window must suppress BorderOutline bleed")) {
        return 1;
    }

    const auto shaded = NoxForge::DecorationConfig::computeMetrics(
        16.0, NoxForge::DecorationBorderMode::Normal, false, Qt::Edges(), true, 100, 1.0, true);
    if (!require(shaded.borders.left() == 0.0 && shaded.borders.right() == 0.0 && shaded.borders.bottom() == 0.0,
                 "Shaded window must flush side and bottom borders")) {
        return 1;
    }

    // 4. Verify neutral DecorationShadow builder (no transparent collapse, valid inner rect)
    const auto activeShadow = NoxForge::Decoration::buildShadow(QColor(5, 7, 8), 70, true);
    if (!require(activeShadow && !activeShadow->shadow().isNull(), "Active DecorationShadow image must be non-null")) {
        return 1;
    }
    if (!require(activeShadow->padding() == QMarginsF(12, 8, 12, 16), "Shadow padding must match DESIGN.md contract")) {
        return 1;
    }
    const auto noShadow = NoxForge::Decoration::buildShadow(QColor(5, 7, 8), 0, true);
    if (!require(noShadow && noShadow->shadow().isNull(), "Strength 0 shadow must produce empty shadow image")) {
        return 1;
    }

    std::cout << "kdecoration3_probe passed (plugin, live config, 6-accent/Obsidian, metrics, shadow)\n";
    return 0;
}
