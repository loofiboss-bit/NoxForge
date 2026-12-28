// SPDX-License-Identifier: MIT
#include "noxforgedecoration.h"
#include "noxforgedecorationbutton.h"

#include <kdecoration3/decoratedwindow.h>
#include <kdecoration3/decorationsettings.h>
#include <kdecoration3/scalehelpers.h>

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
        updateBorderOutline();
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
    connect(win, &KDecoration3::DecoratedWindow::maximizedHorizontallyChanged, this, &Decoration::reconfigure);
    connect(win, &KDecoration3::DecoratedWindow::maximizedVerticallyChanged, this, &Decoration::reconfigure);
    connect(win, &KDecoration3::DecoratedWindow::shadedChanged, this, &Decoration::reconfigure);
    connect(win, &KDecoration3::DecoratedWindow::scaleChanged, this, &Decoration::reconfigure);
    connect(win, &KDecoration3::DecoratedWindow::adjacentScreenEdgesChanged, this, &Decoration::reconfigure);
    connect(win, &KDecoration3::DecoratedWindow::resizeableChanged, this, &Decoration::reconfigure);
    connect(win, &KDecoration3::DecoratedWindow::providesContextHelpChanged, this, &Decoration::updateButtonsGeometry);
    connect(win, &KDecoration3::DecoratedWindow::hasApplicationMenuChanged, this, &Decoration::updateButtonsGeometry);

    if (m_leftButtons) {
        connect(m_leftButtons.get(), &KDecoration3::DecorationButtonGroup::geometryChanged, this, [this]() {
            update();
        });
    }
    if (m_rightButtons) {
        connect(m_rightButtons.get(), &KDecoration3::DecorationButtonGroup::geometryChanged, this, [this]() {
            updateButtonsGeometry();
            update();
        });
    }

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
    const qreal scale = (win && win->scale() > 0.0) ? win->scale() : 1.0;
    const bool shaded = win && win->isShaded();
    m_metrics = DecorationConfig::computeMetrics(fontH, mode, maximized, edges, resizeable, opacity, scale, shaded);

    setBorders(m_metrics.borders);
    setResizeOnlyBorders(m_metrics.resizeOnlyBorders);
    setOpaque(m_metrics.opaque);
    setBorderRadius(KDecoration3::BorderRadius(
        m_metrics.cornerRadiusTop,
        m_metrics.cornerRadiusTop,
        m_metrics.cornerRadiusBottom,
        m_metrics.cornerRadiusBottom));

    updateBorderOutline();
}

void Decoration::updateBorderOutline()
{
    const auto *win = window();
    const auto colors = m_config ? m_config->resolveColors() : DecorationResolvedColors{};
    const bool active = !win || win->isActive();
    setBorderOutline(KDecoration3::BorderOutline(
        m_metrics.borderWidth,
        active ? colors.borderActive : colors.borderInactive,
        borderRadius()));
}

void Decoration::updateButtonsGeometry()
{
    const auto *win = window();
    const qreal scale = (win && win->scale() > 0.0) ? win->scale() : 1.0;
    const qreal titleH = m_metrics.titlebarHeight;
    const qreal btnSize = KDecoration3::snapToPixelGrid(std::max(20.0, titleH - 6.0), scale);
    const qreal topOffset = KDecoration3::snapToPixelGrid((titleH - btnSize) * 0.5, scale);
    const qreal sidePad = KDecoration3::snapToPixelGrid(6.0, scale);
    const qreal spacing = KDecoration3::snapToPixelGrid(2.0, scale);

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
    const qreal leftLimit = m_metrics.borders.left() + sidePad;
    const qreal rightLimit = std::max(leftLimit, totalWidth - m_metrics.borders.right() - sidePad);
    qreal leftEnd = leftLimit;
    if (m_leftButtons) {
        const qreal leftX = KDecoration3::snapToPixelGrid(leftLimit, scale);
        m_leftButtons->setPos(QPointF(leftX, topOffset));
        leftEnd = leftX + m_leftButtons->geometry().width();
    }
    if (m_rightButtons) {
        const qreal rightWidth = m_rightButtons->geometry().width();
        const qreal idealRightX = rightLimit - rightWidth;
        const qreal maxRightX = std::max(leftLimit, rightLimit - rightWidth);
        const qreal minRightX = std::min(leftEnd + spacing, maxRightX);
        const qreal clampedRightX = std::clamp(idealRightX, minRightX, maxRightX);
        m_rightButtons->setPos(QPointF(KDecoration3::snapToPixelGrid(clampedRightX, scale), topOffset));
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
    const bool tiled = win && win->adjacentScreenEdges() != Qt::Edges();
    const bool shaded = win && win->isShaded();
    const bool rtl = QGuiApplication::layoutDirection() == Qt::RightToLeft;
    const qreal scale = (win && win->scale() > 0.0) ? win->scale() : 1.0;
    const qreal px = KDecoration3::pixelSize(scale);

    const QRectF frameRect = rect();
    const qreal titleH = m_metrics.titlebarHeight;
    const qreal rTop = m_metrics.cornerRadiusTop;
    const qreal rBottom = m_metrics.cornerRadiusBottom;

    painter->save();
    painter->setRenderHint(QPainter::Antialiasing, true);
    painter->setLayoutDirection(rtl ? Qt::RightToLeft : Qt::LeftToRight);

    // 1. Titlebar background surface
    QColor titleBg = active ? colors.titlebarActive : colors.titlebarInactive;
    const qreal titleAlpha = (!maximized && m_config && m_config->titlebarOpacity() < 100)
        ? (static_cast<qreal>(m_config->titlebarOpacity()) / 100.0)
        : 1.0;
    titleBg.setAlphaF(titleAlpha);

    QPainterPath titlePath;
    if (rTop > 0.0) {
        if (shaded && rBottom > 0.0) {
            titlePath.addRoundedRect(QRectF(frameRect.left(), frameRect.top(), frameRect.width(), titleH), rTop, rTop);
        } else {
            titlePath.moveTo(frameRect.left(), titleH);
            titlePath.lineTo(frameRect.left(), frameRect.top() + rTop);
            titlePath.quadTo(frameRect.topLeft(), QPointF(frameRect.left() + rTop, frameRect.top()));
            titlePath.lineTo(frameRect.right() - rTop, frameRect.top());
            titlePath.quadTo(frameRect.topRight(), QPointF(frameRect.right(), frameRect.top() + rTop));
            titlePath.lineTo(frameRect.right(), titleH);
            titlePath.closeSubpath();
        }
    } else {
        titlePath.addRect(QRectF(frameRect.left(), frameRect.top(), frameRect.width(), titleH));
    }

    painter->fillPath(titlePath, titleBg);

    // 2. Side & bottom frame borders when floating (rounded bottom corners matching BorderRadius)
    const QColor borderColor = active ? colors.borderActive : colors.borderInactive;
    if (!shaded && (m_metrics.borders.left() > 0.0 || m_metrics.borders.right() > 0.0 || m_metrics.borders.bottom() > 0.0)) {
        if (rBottom > 0.0 && m_metrics.borders.left() > 0.0 && m_metrics.borders.right() > 0.0 && m_metrics.borders.bottom() > 0.0) {
            QPainterPath outerPath;
            outerPath.moveTo(frameRect.left(), titleH);
            outerPath.lineTo(frameRect.left(), frameRect.bottom() - rBottom);
            outerPath.quadTo(frameRect.bottomLeft(), QPointF(frameRect.left() + rBottom, frameRect.bottom()));
            outerPath.lineTo(frameRect.right() - rBottom, frameRect.bottom());
            outerPath.quadTo(frameRect.bottomRight(), QPointF(frameRect.right(), frameRect.bottom() - rBottom));
            outerPath.lineTo(frameRect.right(), titleH);
            outerPath.closeSubpath();

            const QRectF clientRect(
                frameRect.left() + m_metrics.borders.left(),
                titleH,
                std::max(0.0, frameRect.width() - m_metrics.borders.left() - m_metrics.borders.right()),
                std::max(0.0, frameRect.height() - titleH - m_metrics.borders.bottom()));
            const qreal innerR = std::max(0.0, rBottom - m_metrics.borders.bottom());
            QPainterPath innerPath;
            if (innerR > 0.0) {
                innerPath.moveTo(clientRect.left(), clientRect.top());
                innerPath.lineTo(clientRect.left(), clientRect.bottom() - innerR);
                innerPath.quadTo(clientRect.bottomLeft(), QPointF(clientRect.left() + innerR, clientRect.bottom()));
                innerPath.lineTo(clientRect.right() - innerR, clientRect.bottom());
                innerPath.quadTo(clientRect.bottomRight(), QPointF(clientRect.right(), clientRect.bottom() - innerR));
                innerPath.lineTo(clientRect.right(), clientRect.top());
                innerPath.closeSubpath();
            } else {
                innerPath.addRect(clientRect);
            }
            painter->fillPath(outerPath.subtracted(innerPath), borderColor);
        } else {
            if (m_metrics.borders.left() > 0.0) {
                painter->fillRect(QRectF(frameRect.left(), titleH, m_metrics.borders.left(), frameRect.height() - titleH), borderColor);
            }
            if (m_metrics.borders.right() > 0.0) {
                painter->fillRect(QRectF(frameRect.right() - m_metrics.borders.right(), titleH, m_metrics.borders.right(), frameRect.height() - titleH), borderColor);
            }
            if (m_metrics.borders.bottom() > 0.0) {
                painter->fillRect(QRectF(frameRect.left(), frameRect.bottom() - m_metrics.borders.bottom(), frameRect.width(), m_metrics.borders.bottom()), borderColor);
            }
        }
    }

    // 3. Subtle pixel-snapped top edgeHighlight keyline + bottom titlebar hairline separator
    const bool drawFloatingNotch = active && !maximized && !tiled && rTop > 0.0
        && (!m_config || m_config->forgeNotchEnabled());
    QColor edgeCol = colors.edgeHighlight;
    edgeCol.setAlphaF((active ? 0.85 : 0.40) * titleAlpha);
    const qreal halfPx = px * 0.5;
    const qreal topLineY = KDecoration3::snapToPixelGrid(frameRect.top() + halfPx, scale);
    const qreal topLeftStart = (drawFloatingNotch && !rtl) ? (frameRect.left() + rTop + 2.0) : (frameRect.left() + rTop);
    const qreal topRightEnd = (drawFloatingNotch && rtl) ? (frameRect.right() - rTop - 2.0) : (frameRect.right() - rTop);
    painter->setPen(QPen(edgeCol, px));
    if (topRightEnd > topLeftStart) {
        painter->drawLine(QPointF(topLeftStart, topLineY), QPointF(topRightEnd, topLineY));
    }
    if (!shaded) {
        const qreal sepY = KDecoration3::snapToPixelGrid(titleH - halfPx, scale);
        painter->setPen(QPen(borderColor, px));
        painter->drawLine(QPointF(frameRect.left(), sepY),
                          QPointF(frameRect.right(), sepY));
    }

    // 4. Precision 1px Forge Notch corner hairline on floating active windows only (matches Aurorae v2;
    //    maximized and tiled windows stay completely clean with zero corner triangle or dot)
    if (drawFloatingNotch) {
        const qreal notch = m_metrics.forgeNotchPx;
        const qreal leg = rTop + 2.0;
        QPainterPath notchStroke;
        if (!rtl) {
            const qreal x0 = KDecoration3::snapToPixelGrid(frameRect.left() + halfPx, scale);
            notchStroke.moveTo(x0, frameRect.top() + leg);
            notchStroke.lineTo(x0, frameRect.top() + notch);
            notchStroke.lineTo(frameRect.left() + notch, topLineY);
            notchStroke.lineTo(frameRect.left() + leg, topLineY);
        } else {
            const qreal x1 = KDecoration3::snapToPixelGrid(frameRect.right() - halfPx, scale);
            notchStroke.moveTo(x1, frameRect.top() + leg);
            notchStroke.lineTo(x1, frameRect.top() + notch);
            notchStroke.lineTo(frameRect.right() - notch, topLineY);
            notchStroke.lineTo(frameRect.right() - leg, topLineY);
        }
        painter->save();
        painter->setClipPath(titlePath);
        QPen notchPen(colors.accent, px, Qt::SolidLine, Qt::FlatCap, Qt::MiterJoin);
        painter->setPen(notchPen);
        painter->setBrush(Qt::NoBrush);
        painter->drawPath(notchStroke);
        painter->restore();
    }

    // 5. Optional opt-in centered active accent rail (disabled by default for a clean titlebar)
    if (active && m_config && m_config->accentRailEnabled()) {
        const qreal railW = m_metrics.accentRailWidth;
        const qreal railH = m_metrics.accentRailHeight;
        const qreal railY = KDecoration3::snapToPixelGrid(frameRect.top() + std::max(1.5, px * 1.5), scale);
        const QRectF railRect(KDecoration3::snapToPixelGrid(frameRect.center().x() - railW * 0.5, scale),
                              railY, railW, railH);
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
            // Qt::ElideRight always truncates the logical end of text (visual left for RTL scripts).
            const QString elided = fm.elidedText(win->caption(), Qt::ElideRight, availW);
            painter->drawText(QRectF(leftBound, frameRect.top(), availW, titleH),
                              Qt::AlignCenter | Qt::TextSingleLine,
                              elided);
        }
    }

    // 7. Window buttons clipped cleanly to the titlebar bounds (protects narrow windows)
    painter->save();
    painter->setClipRect(QRectF(frameRect.left(), frameRect.top(), frameRect.width(), titleH), Qt::IntersectClip);
    if (m_leftButtons) {
        m_leftButtons->paint(painter, repaintArea);
    }
    if (m_rightButtons) {
        m_rightButtons->paint(painter, repaintArea);
    }
    painter->restore();

    painter->restore();
}

} // namespace NoxForge
