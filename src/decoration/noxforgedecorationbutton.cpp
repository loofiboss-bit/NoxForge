// SPDX-License-Identifier: MIT
#include "noxforgedecorationbutton.h"
#include "noxforgedecoration.h"

#include <kdecoration3/decoratedwindow.h>

#include <QEasingCurve>
#include <QPainter>
#include <QPainterPath>
#include <QPen>

#include <algorithm>
#include <cmath>

namespace NoxForge
{

DecorationButton::DecorationButton(KDecoration3::DecorationButtonType type,
                                   Decoration *decoration,
                                   QObject *parent)
    : KDecoration3::DecorationButton(type, decoration, parent)
{
    m_hoverAnim.setDuration(120);
    m_hoverAnim.setEasingCurve(QEasingCurve::OutCubic);
    connect(&m_hoverAnim, &QVariantAnimation::valueChanged, this, [this](const QVariant &value) {
        m_hoverProgress = value.toReal();
        update();
    });

    connect(this, &KDecoration3::DecorationButton::hoveredChanged, this, &DecorationButton::updateHoverAnimation);
    connect(this, &KDecoration3::DecorationButton::pressedChanged, this, [this](bool) { update(); });
    connect(this, &KDecoration3::DecorationButton::checkedChanged, this, [this](bool) { update(); });
}

KDecoration3::DecorationButton *DecorationButton::create(KDecoration3::DecorationButtonType type,
                                                         KDecoration3::Decoration *decoration,
                                                         QObject *parent)
{
    auto *nfDeco = qobject_cast<Decoration *>(decoration);
    if (!nfDeco) {
        return nullptr;
    }
    return new DecorationButton(type, nfDeco, parent);
}

void DecorationButton::updateHoverAnimation(bool hovered)
{
    const auto *nfDeco = qobject_cast<Decoration *>(decoration());
    const bool reduced = nfDeco && nfDeco->config() && nfDeco->config()->reducedMotion();
    const qreal scale = (nfDeco && nfDeco->config()) ? nfDeco->config()->motionScale() : 1.0;
    const qreal target = (hovered && isEnabled()) ? 1.0 : 0.0;
    if (reduced || scale <= 0.0) {
        m_hoverAnim.stop();
        m_hoverProgress = target;
        update();
        return;
    }
    m_hoverAnim.stop();
    const qreal baseMs = 120.0 * scale;
    const int remainingMs = std::max(1, static_cast<int>(std::lround(baseMs * std::abs(target - m_hoverProgress))));
    m_hoverAnim.setDuration(remainingMs);
    m_hoverAnim.setStartValue(m_hoverProgress);
    m_hoverAnim.setEndValue(target);
    m_hoverAnim.start();
}

void DecorationButton::paint(QPainter *painter, const QRectF &repaintArea)
{
    Q_UNUSED(repaintArea);
    if (!isVisible()) {
        return;
    }

    const auto *nfDeco = qobject_cast<Decoration *>(decoration());
    if (!nfDeco || !nfDeco->config()) {
        return;
    }

    const auto colors = nfDeco->config()->resolveColors();
    const auto *win = nfDeco->window();
    const bool active = win ? win->isActive() : true;
    const bool isClose = (type() == KDecoration3::DecorationButtonType::Close);

    painter->save();
    painter->setRenderHint(QPainter::Antialiasing, true);

    const QRectF r = geometry().adjusted(2.0, 2.0, -2.0, -2.0);
    if (r.width() <= 0.0 || r.height() <= 0.0) {
        painter->restore();
        return;
    }
    if (isEnabled()) {
        if (isPressed()) {
            QColor bg = isClose ? colors.closeDanger : colors.buttonPressed;
            if (isClose) {
                bg.setAlphaF(0.28);
            }
            painter->setPen(Qt::NoPen);
            painter->setBrush(bg);
            painter->drawRoundedRect(r, 4.0, 4.0);
        } else if (m_hoverProgress > 0.01) {
            QColor bg = isClose ? colors.closeDanger : colors.buttonHover;
            bg.setAlphaF((isClose ? 0.20 : 0.85) * m_hoverProgress);
            painter->setPen(Qt::NoPen);
            painter->setBrush(bg);
            painter->drawRoundedRect(r, 4.0, 4.0);
        }
    }

    QColor glyphColor = active ? colors.textActive : colors.textInactive;
    if (!isEnabled()) {
        glyphColor.setAlphaF(0.42);
    } else if (isClose && (isHovered() || isPressed())) {
        glyphColor = colors.closeDanger;
    } else if (isChecked() && (type() == KDecoration3::DecorationButtonType::KeepAbove
                               || type() == KDecoration3::DecorationButtonType::KeepBelow
                               || type() == KDecoration3::DecorationButtonType::OnAllDesktops)) {
        glyphColor = colors.accent;
    }

    paintGlyph(painter, r, glyphColor);
    painter->restore();
}

void DecorationButton::paintGlyph(QPainter *painter, const QRectF &bounds, const QColor &strokeColor) const
{
    const QPointF c = bounds.center();
    const qreal half = std::min(bounds.width(), bounds.height()) * 0.24;

    QPen pen(strokeColor, 1.7, Qt::SolidLine, Qt::RoundCap, Qt::RoundJoin);
    painter->setPen(pen);
    painter->setBrush(Qt::NoBrush);

    switch (type()) {
    case KDecoration3::DecorationButtonType::Close:
        painter->drawLine(QPointF(c.x() - half, c.y() - half), QPointF(c.x() + half, c.y() + half));
        painter->drawLine(QPointF(c.x() + half, c.y() - half), QPointF(c.x() - half, c.y() + half));
        break;

    case KDecoration3::DecorationButtonType::Maximize:
        if (isChecked()) {
            const qreal s = half * 1.45;
            const QRectF front(c.x() - s * 0.62, c.y() - s * 0.38, s, s);
            painter->drawRoundedRect(front, 1.2, 1.2);
            QPainterPath back;
            back.moveTo(front.left() + s * 0.28, front.top());
            back.lineTo(front.left() + s * 0.28, front.top() - s * 0.28);
            back.lineTo(front.right() + s * 0.28, front.top() - s * 0.28);
            back.lineTo(front.right() + s * 0.28, front.bottom() - s * 0.28);
            back.lineTo(front.right(), front.bottom() - s * 0.28);
            painter->drawPath(back);
        } else {
            painter->drawRoundedRect(QRectF(c.x() - half, c.y() - half, half * 2.0, half * 2.0), 1.4, 1.4);
        }
        break;

    case KDecoration3::DecorationButtonType::Minimize:
        painter->drawLine(QPointF(c.x() - half, c.y() + half * 0.45), QPointF(c.x() + half, c.y() + half * 0.45));
        break;

    case KDecoration3::DecorationButtonType::Menu:
    case KDecoration3::DecorationButtonType::ApplicationMenu: {
        const qreal step = half * 0.72;
        painter->drawLine(QPointF(c.x() - half, c.y() - step), QPointF(c.x() + half, c.y() - step));
        painter->drawLine(QPointF(c.x() - half, c.y()), QPointF(c.x() + half, c.y()));
        painter->drawLine(QPointF(c.x() - half, c.y() + step), QPointF(c.x() + half, c.y() + step));
        break;
    }

    case KDecoration3::DecorationButtonType::OnAllDesktops:
        painter->drawEllipse(c, half * 0.85, half * 0.85);
        if (isChecked()) {
            painter->setBrush(strokeColor);
            painter->drawEllipse(c, half * 0.35, half * 0.35);
        }
        break;

    case KDecoration3::DecorationButtonType::KeepAbove: {
        QPainterPath chevron;
        chevron.moveTo(c.x() - half, c.y() + half * 0.35);
        chevron.lineTo(c.x(), c.y() - half * 0.55);
        chevron.lineTo(c.x() + half, c.y() + half * 0.35);
        painter->drawPath(chevron);
        break;
    }

    case KDecoration3::DecorationButtonType::KeepBelow: {
        QPainterPath chevron;
        chevron.moveTo(c.x() - half, c.y() - half * 0.35);
        chevron.lineTo(c.x(), c.y() + half * 0.55);
        chevron.lineTo(c.x() + half, c.y() - half * 0.35);
        painter->drawPath(chevron);
        break;
    }

    case KDecoration3::DecorationButtonType::Shade: {
        painter->drawLine(QPointF(c.x() - half, c.y() - half * 0.55), QPointF(c.x() + half, c.y() - half * 0.55));
        QPainterPath arrow;
        const qreal dir = isChecked() ? 1.0 : -1.0;
        arrow.moveTo(c.x() - half * 0.75, c.y() + dir * half * 0.15);
        arrow.lineTo(c.x(), c.y() + dir * half * 0.75);
        arrow.lineTo(c.x() + half * 0.75, c.y() + dir * half * 0.15);
        painter->drawPath(arrow);
        break;
    }

    case KDecoration3::DecorationButtonType::ContextHelp: {
        QPainterPath qmark;
        qmark.moveTo(c.x() - half * 0.58, c.y() - half * 0.42);
        qmark.cubicTo(c.x() - half * 0.58, c.y() - half * 1.12,
                      c.x() + half * 0.65, c.y() - half * 1.12,
                      c.x() + half * 0.62, c.y() - half * 0.35);
        qmark.cubicTo(c.x() + half * 0.58, c.y() + half * 0.05,
                      c.x(), c.y() + half * 0.08,
                      c.x(), c.y() + half * 0.35);
        painter->drawPath(qmark);
        painter->setPen(Qt::NoPen);
        painter->setBrush(strokeColor);
        painter->drawEllipse(QPointF(c.x(), c.y() + half * 0.85), 1.0, 1.0);
        break;
    }

    case KDecoration3::DecorationButtonType::ExcludeFromCapture:
    default:
        painter->drawEllipse(c, half * 0.75, half * 0.75);
        break;
    }
}

} // namespace NoxForge
