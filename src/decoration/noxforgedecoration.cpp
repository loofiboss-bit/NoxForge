// SPDX-License-Identifier: MIT
#include "noxforgedecoration.h"
#include "noxforgedecorationbutton.h"

#include <kdecoration3/decoratedwindow.h>
#include <kdecoration3/decorationsettings.h>

#include <QFontMetricsF>
#include <QGuiApplication>
#include <QImage>
#include <QLinearGradient>
#include <QPainter>
#include <QPainterPath>
#include <QPolygonF>
#include <QRadialGradient>
#include <QVariantMap>

#include <algorithm>
#include <cmath>

namespace NoxForge
{

namespace
{
QString extractThemeName(const QVariantList &args)
{
    for (const QVariant &arg : args) {
        if (arg.typeId() == QMetaType::QVariantMap) {
            const QVariantMap map = arg.toMap();
            const QString theme = map.value(QStringLiteral("theme")).toString();
            if (!theme.isEmpty()) {
                return theme;
            }
        }
    }
    return {};
}
} // namespace

Decoration::Decoration(QObject *parent, const QVariantList &args)
    : KDecoration3::Decoration(parent, args)
    , m_themeName(extractThemeName(args))
{
}

bool Decoration::init()
{
    auto *win = window();
    if (!win) {
        return false;
    }

    m_config = std::make_unique<DecorationConfig>(m_themeName, QString(), this);
    connect(m_config.get(), &DecorationConfig::configChanged, this, &Decoration::reconfigure);

    m_leftButtons = std::make_unique<KDecoration3::DecorationButtonGroup>(
        KDecoration3::DecorationButtonGroup::Position::Left,
        this,
        &DecorationButton::create);
    m_rightButtons = std::make_unique<KDecoration3::DecorationButtonGroup>(
        KDecoration3::DecorationButtonGroup::Position::Right,
        this,
        &DecorationButton::create);

    connect(win, &KDecoration3::DecoratedWindow::activeChanged, this, [this]() {
        updateShadow();
        update();
    });
    connect(win, &KDecoration3::DecoratedWindow::captionChanged, this, [this]() { update(); });
    connect(win, &KDecoration3::DecoratedWindow::widthChanged, this, [this]() {
        updateButtonsGeometry();
        update();
    });
    connect(win, &KDecoration3::DecoratedWindow::heightChanged, this, [this]() { update(); });
    connect(win, &KDecoration3::DecoratedWindow::maximizedChanged, this, &Decoration::reconfigure);
    connect(win, &KDecoration3::DecoratedWindow::adjacentScreenEdgesChanged, this, &Decoration::reconfigure);
    connect(win, &KDecoration3::DecoratedWindow::resizeableChanged, this, &Decoration::reconfigure);
    connect(win, &KDecoration3::DecoratedWindow::paletteChanged, this, [this]() { update(); });

    if (const auto s = settings()) {
        connect(s.get(), &KDecoration3::DecorationSettings::reconfigured, this, &Decoration::reconfigure);
        connect(s.get(), &KDecoration3::DecorationSettings::fontChanged, this, &Decoration::reconfigure);
        connect(s.get(), &KDecoration3::DecorationSettings::borderSizeChanged, this, &Decoration::reconfigure);
        connect(s.get(), &KDecoration3::DecorationSettings::decorationButtonsLeftChanged, this, &Decoration::updateButtonsGeometry);
        connect(s.get(), &KDecoration3::DecorationSettings::decorationButtonsRightChanged, this, &Decoration::updateButtonsGeometry);
    }

    reconfigure();
    return true;
}

void Decoration::reconfigure()
{
    recalculateBorders();
    updateButtonsGeometry();
    updateShadow();
    update();
}

void Decoration::recalculateBorders()
{
    const auto *win = window();
    const auto s = settings();
    const qreal fontH = s ? s->fontMetrics().height() : 16.0;
    const bool maximized = win && win->isMaximized();
    const Qt::Edges edges = win ? win->adjacentScreenEdges() : Qt::Edges();
    const bool resizeable = !win || win->isResizeable();

    DecorationBorderMode mode = m_config ? m_config->borderMode() : DecorationBorderMode::Tiny;
    if (s && mode == DecorationBorderMode::Tiny) {
        switch (s->borderSize()) {
        case KDecoration3::BorderSize::None:
        case KDecoration3::BorderSize::NoSides:
            mode = DecorationBorderMode::None;
            break;
        case KDecoration3::BorderSize::Normal:
            mode = DecorationBorderMode::Normal;
            break;
        case KDecoration3::BorderSize::Large:
        case KDecoration3::BorderSize::VeryLarge:
        case KDecoration3::BorderSize::Huge:
        case KDecoration3::BorderSize::VeryHuge:
        case KDecoration3::BorderSize::Oversized:
            mode = DecorationBorderMode::Large;
            break;
        case KDecoration3::BorderSize::Tiny:
        default:
            mode = DecorationBorderMode::Tiny;
            break;
        }
    }

    const int opacity = m_config ? m_config->titlebarOpacity() : 100;
    m_metrics = DecorationConfig::computeMetrics(fontH, mode, maximized, edges, resizeable, opacity);

    setBorders(m_metrics.borders);
    setResizeOnlyBorders(m_metrics.resizeOnlyBorders);
    setOpaque(m_metrics.opaque);
    setBorderRadius(KDecoration3::BorderRadius(
        m_metrics.cornerRadiusTop,
        m_metrics.cornerRadiusTop,
        m_metrics.cornerRadiusBottom,
        m_metrics.cornerRadiusBottom));

    const auto colors = m_config ? m_config->resolveColors() : DecorationResolvedColors{};
    const bool active = !win || win->isActive();
    setBorderOutline(KDecoration3::BorderOutline(
        m_metrics.borderWidth,
        active ? colors.borderActive : colors.borderInactive,
        borderRadius()));
}

void Decoration::updateButtonsGeometry()
{
    const qreal titleH = m_metrics.titlebarHeight;
    const qreal btnSize = std::max(20.0, titleH - 6.0);
    const qreal topOffset = std::floor((titleH - btnSize) * 0.5);
    const qreal sidePad = 6.0;
    const qreal spacing = 2.0;

    auto configureGroup = [&](KDecoration3::DecorationButtonGroup *group) {
        if (!group) {
            return;
        }
        group->setSpacing(spacing);
        for (auto *btn : group->buttons()) {
            btn->setGeometry(QRectF(QPointF(0.0, 0.0), QSizeF(btnSize, btnSize)));
        }
    };

    configureGroup(m_leftButtons.get());
    configureGroup(m_rightButtons.get());

    const qreal totalWidth = size().width();
    if (m_leftButtons) {
        m_leftButtons->setPos(QPointF(m_metrics.borders.left() + sidePad, topOffset));
    }
    if (m_rightButtons) {
        const qreal rightWidth = m_rightButtons->geometry().width();
        m_rightButtons->setPos(QPointF(totalWidth - m_metrics.borders.right() - sidePad - rightWidth, topOffset));
    }

    setTitleBar(QRectF(m_metrics.borders.left(), 0.0,
                       std::max(0.0, totalWidth - m_metrics.borders.left() - m_metrics.borders.right()),
                       titleH));
}

std::shared_ptr<KDecoration3::DecorationShadow> Decoration::buildShadow(const QColor &shadowColor,
                                                                        int shadowStrength,
                                                                        bool active)
{
    auto shadow = std::make_shared<KDecoration3::DecorationShadow>();
    if (shadowStrength <= 0) {
        return shadow;
    }

    const int padLeft = 12;
    const int padRight = 12;
    const int padTop = 8;
    const int padBottom = 16;
    const int innerW = 24;
    const int innerH = 24;
    const int imgW = padLeft + innerW + padRight;
    const int imgH = padTop + innerH + padBottom;

    QImage img(imgW, imgH, QImage::Format_ARGB32_Premultiplied);
    img.fill(Qt::transparent);

    const qreal alphaScale = (static_cast<qreal>(std::clamp(shadowStrength, 0, 100)) / 100.0)
        * (active ? 0.42 : 0.24);

    QPainter p(&img);
    p.setRenderHint(QPainter::Antialiasing, true);
    p.setPen(Qt::NoPen);

    // Soft stepped neutral ambient shadow (zero colored glow, zero SVG filter).
    constexpr int kSteps = 6;
    for (int i = 0; i < kSteps; ++i) {
        const qreal t = static_cast<qreal>(i + 1) / static_cast<qreal>(kSteps);
        const qreal insetX = padLeft * (1.0 - t);
        const qreal insetTop = padTop * (1.0 - t);
        const qreal insetBottom = padBottom * (1.0 - t);
        QColor layer = shadowColor;
        layer.setAlphaF(alphaScale * (1.0 - t * 0.72) / static_cast<qreal>(kSteps) * 2.2);
        p.setBrush(layer);
        const QRectF r(insetX, insetTop, imgW - insetX * 2.0, imgH - insetTop - insetBottom);
        p.drawRoundedRect(r, 8.0, 8.0);
    }

    p.setCompositionMode(QPainter::CompositionMode_Clear);
    p.fillRect(QRectF(padLeft, padTop, innerW, innerH), Qt::transparent);
    p.end();

    shadow->setShadow(img);
    shadow->setInnerShadowRect(QRectF(padLeft, padTop, innerW, innerH));
    shadow->setPadding(QMarginsF(padLeft, padTop, padRight, padBottom));
    return shadow;
}

void Decoration::updateShadow()
{
    const auto *win = window();
    if (win && win->isMaximized()) {
        setShadow(nullptr);
        return;
    }
    const auto colors = m_config ? m_config->resolveColors() : DecorationResolvedColors{};
    const int strength = m_config ? m_config->shadowStrength() : 70;
    const bool active = !win || win->isActive();
    setShadow(buildShadow(colors.shadowColor, strength, active));
}

void Decoration::paint(QPainter *painter, const QRectF &repaintArea)
{
    const auto *win = window();
    const auto colors = m_config ? m_config->resolveColors() : DecorationResolvedColors{};
    const bool active = !win || win->isActive();
    const bool maximized = win && win->isMaximized();
    const bool rtl = QGuiApplication::layoutDirection() == Qt::RightToLeft;

    const QRectF frameRect = rect();
    const qreal titleH = m_metrics.titlebarHeight;
    const qreal rTop = m_metrics.cornerRadiusTop;

    painter->save();
    painter->setRenderHint(QPainter::Antialiasing, true);

    // 1. Titlebar background surface
    QColor titleBg = active ? colors.titlebarActive : colors.titlebarInactive;
    if (!maximized && m_config && m_config->titlebarOpacity() < 100) {
        titleBg.setAlphaF(static_cast<qreal>(m_config->titlebarOpacity()) / 100.0);
    }

    QPainterPath titlePath;
    if (rTop > 0.0) {
        titlePath.moveTo(frameRect.left(), titleH);
        titlePath.lineTo(frameRect.left(), frameRect.top() + rTop);
        titlePath.quadTo(frameRect.topLeft(), QPointF(frameRect.left() + rTop, frameRect.top()));
        titlePath.lineTo(frameRect.right() - rTop, frameRect.top());
        titlePath.quadTo(frameRect.topRight(), QPointF(frameRect.right(), frameRect.top() + rTop));
        titlePath.lineTo(frameRect.right(), titleH);
        titlePath.closeSubpath();
    } else {
        titlePath.addRect(QRectF(frameRect.left(), frameRect.top(), frameRect.width(), titleH));
    }

    painter->fillPath(titlePath, titleBg);

    // 2. Side & bottom 1px+ frame borders when floating
    const QColor borderColor = active ? colors.borderActive : colors.borderInactive;
    if (m_metrics.borders.left() > 0.0) {
        painter->fillRect(QRectF(frameRect.left(), titleH, m_metrics.borders.left(), frameRect.height() - titleH), borderColor);
    }
    if (m_metrics.borders.right() > 0.0) {
        painter->fillRect(QRectF(frameRect.right() - m_metrics.borders.right(), titleH, m_metrics.borders.right(), frameRect.height() - titleH), borderColor);
    }
    if (m_metrics.borders.bottom() > 0.0) {
        painter->fillRect(QRectF(frameRect.left(), frameRect.bottom() - m_metrics.borders.bottom(), frameRect.width(), m_metrics.borders.bottom()), borderColor);
    }

    // 3. Subtle top edgeHighlight keyline + bottom titlebar hairline separator
    painter->setPen(QPen(colors.edgeHighlight, 1.0));
    painter->drawLine(QPointF(frameRect.left() + rTop, frameRect.top() + 0.5),
                      QPointF(frameRect.right() - rTop, frameRect.top() + 0.5));
    painter->setPen(QPen(borderColor, 1.0));
    painter->drawLine(QPointF(frameRect.left(), titleH - 0.5),
                      QPointF(frameRect.right(), titleH - 0.5));

    // 4. Signature 4px Forge Notch chamfer (active only, RTL-mirrored, razor-sharp vector)
    if (active && (!m_config || m_config->forgeNotchEnabled())) {
        const qreal notch = m_metrics.forgeNotchPx;
        QPolygonF poly;
        if (!rtl) {
            poly << QPointF(frameRect.left(), frameRect.top())
                 << QPointF(frameRect.left() + notch + 2.0, frameRect.top())
                 << QPointF(frameRect.left(), frameRect.top() + notch + 2.0);
        } else {
            poly << QPointF(frameRect.right(), frameRect.top())
                 << QPointF(frameRect.right() - notch - 2.0, frameRect.top())
                 << QPointF(frameRect.right(), frameRect.top() + notch + 2.0);
        }
        painter->setPen(Qt::NoPen);
        painter->setBrush(colors.accent);
        painter->drawPolygon(poly);
    }

    // 5. Active precision accent rail (16x2px centered along top edge; vanishes on inactive windows)
    if (active && (!m_config || m_config->accentRailEnabled())) {
        const qreal railW = m_metrics.accentRailWidth;
        const qreal railH = m_metrics.accentRailHeight;
        const QRectF railRect(frameRect.center().x() - railW * 0.5, frameRect.top() + 1.0, railW, railH);
        painter->setPen(Qt::NoPen);
        painter->setBrush(colors.accent);
        painter->drawRoundedRect(railRect, 1.0, 1.0);
    }

    // 6. Window caption elided cleanly between left & right button groups
    if (win) {
        const qreal leftBound = m_leftButtons ? (m_leftButtons->geometry().right() + 10.0) : (frameRect.left() + 12.0);
        const qreal rightBound = m_rightButtons ? (m_rightButtons->geometry().left() - 10.0) : (frameRect.right() - 12.0);
        const qreal availW = std::max(0.0, rightBound - leftBound);
        if (availW > 8.0) {
            const auto s = settings();
            QFont titleFont = s ? s->font() : painter->font();
            titleFont.setWeight(QFont::DemiBold);
            painter->setFont(titleFont);
            painter->setPen(active ? colors.textActive : colors.textInactive);
            const QFontMetricsF fm(titleFont);
            const QString elided = fm.elidedText(win->caption(), Qt::ElideRight, availW);
            painter->drawText(QRectF(leftBound, frameRect.top(), availW, titleH),
                              Qt::AlignCenter | Qt::TextSingleLine,
                              elided);
        }
    }

    // 7. Window buttons
    if (m_leftButtons) {
        m_leftButtons->paint(painter, repaintArea);
    }
    if (m_rightButtons) {
        m_rightButtons->paint(painter, repaintArea);
    }

    painter->restore();
}

} // namespace NoxForge
