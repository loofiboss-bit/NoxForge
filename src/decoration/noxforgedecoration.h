// SPDX-License-Identifier: MIT
#pragma once

#include "noxforgedecorationconfig.h"

#include <kdecoration3/decoration.h>
#include <kdecoration3/decorationbuttongroup.h>
#include <kdecoration3/decorationshadow.h>

#include <memory>

namespace NoxForge
{

class Decoration : public KDecoration3::Decoration
{
    Q_OBJECT

public:
    explicit Decoration(QObject *parent = nullptr, const QVariantList &args = {});
    ~Decoration() override = default;

    bool init() override;
    void paint(QPainter *painter, const QRectF &repaintArea) override;

    DecorationConfig *config() const { return m_config.get(); }

    static std::shared_ptr<KDecoration3::DecorationShadow> buildShadow(const QColor &shadowColor,
                                                                       int shadowStrength,
                                                                       bool active);

private:
    void reconfigure();
    void recalculateBorders();
    void updateBorderOutline();
    void updateButtonsGeometry();
    void updateShadow();

    QString m_themeName;
    std::unique_ptr<DecorationConfig> m_config;
    std::unique_ptr<KDecoration3::DecorationButtonGroup> m_leftButtons;
    std::unique_ptr<KDecoration3::DecorationButtonGroup> m_rightButtons;
    DecorationMetrics m_metrics;
};

} // namespace NoxForge
