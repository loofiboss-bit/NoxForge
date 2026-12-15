// SPDX-License-Identifier: MIT
#include "noxforgeappletbackend.h"

#include <QQmlEngine>
#include <QQmlExtensionPlugin>
#include <QtQml>

class NoxForgeAppletPlugin : public QQmlExtensionPlugin
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QQmlExtensionInterface_iid)

public:
    void registerTypes(const char *uri) override
    {
        Q_ASSERT(QLatin1String(uri) == QLatin1String("io.github.loofiboss.noxforge.applet"));
        qmlRegisterType<NoxForge::AppletBackend>(uri, 1, 0, "AppletBackend");
    }
};

#include "noxforgeappletplugin.moc"
