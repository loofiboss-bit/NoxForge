// SPDX-License-Identifier: MIT
#include "noxforgedecoration.h"

#include <KPluginFactory>
#include <kdecoration3/decorationthemeprovider.h>

namespace NoxForge
{

class ThemeProvider : public KDecoration3::DecorationThemeProvider
{
    Q_OBJECT

public:
    explicit ThemeProvider(QObject *parent = nullptr, const QVariantList &args = {})
        : KDecoration3::DecorationThemeProvider(parent)
    {
        Q_UNUSED(args);
    }

    QList<KDecoration3::DecorationThemeMetaData> themes() const override
    {
        QList<KDecoration3::DecorationThemeMetaData> list;

        KDecoration3::DecorationThemeMetaData graphite;
        graphite.setPluginId(QStringLiteral("io.github.loofiboss.noxforge"));
        graphite.setThemeName(QStringLiteral("NoxForge"));
        graphite.setVisibleName(QStringLiteral("NoxForge (Graphite)"));
        graphite.setBorderSize(KDecoration3::BorderSize::Tiny);
        list.append(graphite);

        KDecoration3::DecorationThemeMetaData obsidian;
        obsidian.setPluginId(QStringLiteral("io.github.loofiboss.noxforge"));
        obsidian.setThemeName(QStringLiteral("NoxForgeObsidian"));
        obsidian.setVisibleName(QStringLiteral("NoxForge Obsidian (OLED)"));
        obsidian.setBorderSize(KDecoration3::BorderSize::Tiny);
        list.append(obsidian);

        return list;
    }
};

} // namespace NoxForge

K_PLUGIN_FACTORY_WITH_JSON(NoxForgeDecorationFactory,
                           "noxforgedecoration.json",
                           registerPlugin<NoxForge::Decoration>();
                           registerPlugin<NoxForge::ThemeProvider>();)

#include "noxforgedecorationplugin.moc"
