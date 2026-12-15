// SPDX-License-Identifier: MIT
#pragma once

#include <kdecoration3/decorationbutton.h>

#include <QVariantAnimation>

namespace NoxForge
{

class Decoration;

class DecorationButton : public KDecoration3::DecorationButton
{
    Q_OBJECT

public:
    explicit DecorationButton(KDecoration3::DecorationButtonType type,
                              Decoration *decoration,
                              QObject *parent = nullptr);
    ~DecorationButton() override = default;

    static KDecoration3::DecorationButton *create(KDecoration3::DecorationButtonType type,
                                                  KDecoration3::Decoration *decoration,
                                                  QObject *parent = nullptr);

    void paint(QPainter *painter, const QRectF &repaintArea) override;

private:
    void updateHoverAnimation(bool hovered);
    void paintGlyph(QPainter *painter, const QRectF &bounds, const QColor &strokeColor) const;

    QVariantAnimation m_hoverAnim;
    qreal m_hoverProgress = 0.0;
};

} // namespace NoxForge
