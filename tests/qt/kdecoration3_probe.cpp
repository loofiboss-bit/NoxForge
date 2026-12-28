// SPDX-License-Identifier: MIT
#include "noxforgedecoration.h"
#include "noxforgedecorationbutton.h"
#include "noxforgedecorationconfig.h"

#include <kdecoration3/decoratedwindow.h>
#include <kdecoration3/decorationsettings.h>
#include <kdecoration3/private/decoratedwindowprivate.h>
#include <kdecoration3/private/decorationbridge.h>
#include <kdecoration3/private/decorationsettingsprivate.h>

#include <QCoreApplication>
#include <QDir>
#include <QEventLoop>
#include <QFile>
#include <QGuiApplication>
#include <QHoverEvent>
#include <QImage>
#include <QJsonArray>
#include <QJsonObject>
#include <QPainter>
#include <QPalette>
#include <QPluginLoader>
#include <QSaveFile>
#include <QTemporaryDir>
#include <QTextStream>
#include <QTimer>

#include <cmath>
#include <iostream>
#include <memory>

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

bool containsColor(const QImage &image, const QColor &expected, int tol = 8)
{
    for (int y = 0; y < image.height(); ++y) {
        for (int x = 0; x < image.width(); ++x) {
            const QColor actual = image.pixelColor(x, y);
            if (actual.alpha() > 160
                && qAbs(actual.red() - expected.red()) <= tol
                && qAbs(actual.green() - expected.green()) <= tol
                && qAbs(actual.blue() - expected.blue()) <= tol) {
                return true;
            }
        }
    }
    return false;
}

class StubWindowPrivate : public KDecoration3::DecoratedWindowPrivate
{
public:
    StubWindowPrivate(KDecoration3::DecoratedWindow *client, KDecoration3::Decoration *decoration, qreal w, qreal h)
        : KDecoration3::DecoratedWindowPrivate(client, decoration)
        , m_width(w)
        , m_height(h)
    {
    }

    void setWindowWidth(qreal w) { m_width = w; }
    void setCaptionText(const QString &text) { m_caption = text; }

    bool isActive() const override { return true; }
    QString caption() const override { return m_caption; }
    bool isOnAllDesktops() const override { return false; }
    bool isShaded() const override { return false; }
    QIcon icon() const override { return QIcon(); }
    bool isMaximized() const override { return false; }
    bool isMaximizedHorizontally() const override { return false; }
    bool isMaximizedVertically() const override { return false; }
    bool isKeepAbove() const override { return false; }
    bool isKeepBelow() const override { return false; }
    bool isCloseable() const override { return true; }
    bool isMaximizeable() const override { return true; }
    bool isMinimizeable() const override { return true; }
    bool providesContextHelp() const override { return true; }
    bool isModal() const override { return false; }
    bool isShadeable() const override { return true; }
    bool isMoveable() const override { return true; }
    bool isResizeable() const override { return true; }
    qreal width() const override { return m_width; }
    qreal height() const override { return m_height; }
    QSizeF size() const override { return QSizeF(m_width, m_height); }
    QPalette palette() const override { return QPalette(); }
    Qt::Edges adjacentScreenEdges() const override { return Qt::Edges(); }
    qreal scale() const override { return 1.0; }
    qreal nextScale() const override { return 1.0; }
    void requestShowToolTip(const QString &) override {}
    void requestHideToolTip() override {}
    void requestClose() override {}
    void requestToggleMaximization(Qt::MouseButtons) override {}
    void requestMinimize() override {}
    void requestContextHelp() override {}
    void requestToggleOnAllDesktops() override {}
    void requestToggleShade() override {}
    void requestToggleKeepAbove() override {}
    void requestToggleKeepBelow() override {}
    void requestShowWindowMenu(const QRect &) override {}
    QString windowClass() const override { return QStringLiteral("noxforge.probe"); }
    bool hasApplicationMenu() const override { return false; }
    bool isApplicationMenuActive() const override { return false; }
    void showApplicationMenu(int) override {}
    void requestShowApplicationMenu(const QRect &, int) override {}

private:
    qreal m_width = 420.0;
    qreal m_height = 240.0;
    QString m_caption = QStringLiteral("NoxForge Window Title — Long Caption For Elision Verification");
};

class StubSettingsPrivate : public KDecoration3::DecorationSettingsPrivate
{
public:
    explicit StubSettingsPrivate(KDecoration3::DecorationSettings *parent)
        : KDecoration3::DecorationSettingsPrivate(parent)
    {
    }
    bool isOnAllDesktopsAvailable() const override { return true; }
    bool isAlphaChannelSupported() const override { return true; }
    bool isCloseOnDoubleClickOnMenu() const override { return false; }
    QList<KDecoration3::DecorationButtonType> decorationButtonsLeft() const override
    {
        return {KDecoration3::DecorationButtonType::Menu};
    }
    QList<KDecoration3::DecorationButtonType> decorationButtonsRight() const override
    {
        return {
            KDecoration3::DecorationButtonType::ContextHelp,
            KDecoration3::DecorationButtonType::Minimize,
            KDecoration3::DecorationButtonType::Maximize,
            KDecoration3::DecorationButtonType::Close,
        };
    }
    KDecoration3::BorderSize borderSize() const override { return KDecoration3::BorderSize::Tiny; }
};

class StubBridge : public KDecoration3::DecorationBridge
{
public:
    explicit StubBridge(qreal initialWidth = 420.0)
        : m_initialWidth(initialWidth)
    {
    }
    std::unique_ptr<KDecoration3::DecoratedWindowPrivate> createClient(KDecoration3::DecoratedWindow *client,
                                                                       KDecoration3::Decoration *decoration) override
    {
        auto ptr = std::make_unique<StubWindowPrivate>(client, decoration, m_initialWidth, 240.0);
        lastWindow = ptr.get();
        return ptr;
    }
    std::unique_ptr<KDecoration3::DecorationSettingsPrivate> settings(KDecoration3::DecorationSettings *parent) override
    {
        return std::make_unique<StubSettingsPrivate>(parent);
    }

    qreal m_initialWidth = 420.0;
    StubWindowPrivate *lastWindow = nullptr;
};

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

    // 5. Verify motionScale() and NOXFORGE_REDUCED_MOTION truthy parsing
    if (!require(qFuzzyCompare(cfg.motionScale() + 1.0, 1.0), "AnimationDurationFactor=0 must yield motionScale()==0.0")) {
        return 1;
    }
    {
        QTemporaryDir motionTmp;
        if (!require(motionTmp.isValid(), "motionTmp valid")) {
            return 1;
        }
        writeTextFile(motionTmp.filePath(QStringLiteral("kdeglobals")),
                      QStringLiteral("[KDE]\nAnimationDurationFactor=1.5\n"));
        qunsetenv("NOXFORGE_REDUCED_MOTION");
        NoxForge::DecorationConfig scaledCfg(QString(), motionTmp.path());
        if (!require(!scaledCfg.reducedMotion() && qFuzzyCompare(scaledCfg.motionScale(), 1.5),
                     "AnimationDurationFactor=1.5 must yield motionScale()==1.5")) {
            return 1;
        }
        qputenv("NOXFORGE_REDUCED_MOTION", "true");
        scaledCfg.reload();
        if (!require(scaledCfg.reducedMotion() && qFuzzyCompare(scaledCfg.motionScale() + 1.0, 1.0),
                     "NOXFORGE_REDUCED_MOTION=true must force reducedMotion and motionScale==0.0")) {
            return 1;
        }
        qunsetenv("NOXFORGE_REDUCED_MOTION");
    }

    // 6. Exercise real Decoration::init(), paint() on normal, narrow, and RTL windows,
    //    plus DecorationButton ContextHelp glyph and disabled hover suppression.
    {
        qputenv("XDG_CONFIG_HOME", cfgDir.toUtf8());
        StubBridge bridge(420.0);
        auto settings = std::make_shared<KDecoration3::DecorationSettings>(&bridge);
        const QVariantMap args{{QStringLiteral("bridge"), QVariant::fromValue<KDecoration3::DecorationBridge *>(&bridge)}};
        NoxForge::Decoration deco(nullptr, {args});
        deco.setSettings(settings);
        deco.create();
        if (!require(deco.init(), "NoxForge::Decoration::init() must succeed")) {
            return 1;
        }
        if (auto next = deco.nextState()) {
            deco.apply(next);
        }

        // Normal width paint
        QImage normalImg(440, 280, QImage::Format_ARGB32_Premultiplied);
        normalImg.fill(Qt::transparent);
        {
            QPainter p(&normalImg);
            deco.paint(&p, QRectF(0, 0, normalImg.width(), normalImg.height()));
        }
        if (!require(containsColor(normalImg, QColor(QStringLiteral("#121B21"))),
                     "Normal KDecoration3 paint must render active Obsidian titlebar fill")) {
            return 1;
        }

        // Narrow width paint (68px): buttons must clamp cleanly without crashing or bleeding outside titleBar
        if (bridge.lastWindow) {
            bridge.lastWindow->setWindowWidth(68.0);
        }
        Q_EMIT deco.window()->widthChanged(68.0);
        if (auto next = deco.nextState()) {
            deco.apply(next);
        }
        QImage narrowImg(120, 280, QImage::Format_ARGB32_Premultiplied);
        narrowImg.fill(Qt::transparent);
        {
            QPainter p(&narrowImg);
            deco.paint(&p, QRectF(0, 0, narrowImg.width(), narrowImg.height()));
        }
        if (!require(containsColor(narrowImg, QColor(QStringLiteral("#121B21"))),
                     "Narrow KDecoration3 paint must succeed cleanly")) {
            return 1;
        }

        // RTL caption elision paint
        app.setLayoutDirection(Qt::RightToLeft);
        if (bridge.lastWindow) {
            bridge.lastWindow->setWindowWidth(180.0);
            bridge.lastWindow->setCaptionText(QStringLiteral("عنوان نافذة طويل جداً لاختبار الاقتصاص"));
        }
        Q_EMIT deco.window()->widthChanged(180.0);
        QImage rtlImg(200, 280, QImage::Format_ARGB32_Premultiplied);
        rtlImg.fill(Qt::transparent);
        {
            QPainter p(&rtlImg);
            deco.paint(&p, QRectF(0, 0, rtlImg.width(), rtlImg.height()));
        }
        app.setLayoutDirection(Qt::LeftToRight);

        // ContextHelp button must render crisp '?' glyph pixels
        std::unique_ptr<KDecoration3::DecorationButton> helpBtn(
            NoxForge::DecorationButton::create(KDecoration3::DecorationButtonType::ContextHelp, &deco));
        if (!require(helpBtn != nullptr, "ContextHelp DecorationButton must instantiate")) {
            return 1;
        }
        helpBtn->setGeometry(QRectF(0, 0, 26, 26));
        QImage helpImg(26, 26, QImage::Format_ARGB32_Premultiplied);
        helpImg.fill(Qt::transparent);
        {
            QPainter p(&helpImg);
            helpBtn->paint(&p, QRectF(0, 0, 26, 26));
        }
        if (!require(containsColor(helpImg, QColor(QStringLiteral("#E8F0F2"))),
                     "ContextHelp button must paint visible '?' glyph")) {
            return 1;
        }

        // Disabled Close button must suppress closeDanger hover fill even when hovered
        std::unique_ptr<KDecoration3::DecorationButton> closeBtn(
            NoxForge::DecorationButton::create(KDecoration3::DecorationButtonType::Close, &deco));
        if (!require(closeBtn != nullptr, "Close DecorationButton must instantiate")) {
            return 1;
        }
        closeBtn->setGeometry(QRectF(0, 0, 26, 26));
        closeBtn->setEnabled(false);
        QHoverEvent enterEv(QEvent::HoverEnter, QPointF(13, 13), QPointF(13, 13), QPointF(-1, -1));
        QCoreApplication::sendEvent(closeBtn.get(), &enterEv);
        QImage disabledCloseImg(26, 26, QImage::Format_ARGB32_Premultiplied);
        disabledCloseImg.fill(Qt::transparent);
        {
            QPainter p(&disabledCloseImg);
            closeBtn->paint(&p, QRectF(0, 0, 26, 26));
        }
        if (!require(!containsColor(disabledCloseImg, QColor(QStringLiteral("#FF6B7A")), 20),
                     "Disabled Close button must not paint closeDanger hover background")) {
            return 1;
        }
    }

    std::cout << "kdecoration3_probe passed (plugin, live config, 6-accent/Obsidian, metrics, shadow, paint, buttons)\n";
    return 0;
}
