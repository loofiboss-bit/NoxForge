// SPDX-License-Identifier: MIT
#include "noxforgeappletbackend.h"

#include <QCoreApplication>
#include <QDir>
#include <QEventLoop>
#include <QFile>
#include <QPluginLoader>
#include <QSignalSpy>
#include <QTemporaryDir>
#include <QTextStream>
#include <QTimer>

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

bool writeExecutable(const QString &path, const QString &content)
{
    QFile f(path);
    if (!f.open(QIODevice::WriteOnly | QIODevice::Truncate | QIODevice::Text)) {
        return false;
    }
    QTextStream ts(&f);
    ts << content;
    f.close();
    return f.setPermissions(QFileDevice::ReadOwner | QFileDevice::WriteOwner | QFileDevice::ExeOwner
                            | QFileDevice::ReadGroup | QFileDevice::ExeGroup);
}
} // namespace

int main(int argc, char *argv[])
{
    QCoreApplication app(argc, argv);

    // 1. Verify QML extension plugin shared object loads cleanly if path provided
    if (argc > 1) {
        QPluginLoader loader(QString::fromLocal8Bit(argv[1]));
        if (!require(loader.load(), "Qt 6 applet QML extension plugin must load cleanly")) {
            std::cerr << "Loader error: " << loader.errorString().toStdString() << "\n";
            return 1;
        }
        loader.unload();
    }

    // 2. Verify strict security allowlist
    QString reason;
    if (!require(NoxForge::AppletBackend::isAllowedAction(QStringLiteral("switch"), {QStringLiteral("obsidian")}),
                 "switch obsidian should be allowed")) {
        return 1;
    }
    if (!require(NoxForge::AppletBackend::isAllowedAction(QStringLiteral("accent"), {QStringLiteral("crimson")}),
                 "accent crimson should be allowed")) {
        return 1;
    }
    if (!require(NoxForge::AppletBackend::isAllowedAction(QStringLiteral("accent"), {QStringLiteral("custom"), QStringLiteral("#93C5FD")}),
                 "accent custom valid hex should be allowed")) {
        return 1;
    }
    if (!require(NoxForge::AppletBackend::isAllowedAction(QStringLiteral("decoration"), {QStringLiteral("--mode"), QStringLiteral("kdecoration")}),
                 "decoration --mode kdecoration should be allowed")) {
        return 1;
    }
    if (!require(NoxForge::AppletBackend::isAllowedAction(QStringLiteral("repair"), {QStringLiteral("--dry-run")}),
                 "repair --dry-run should be allowed")) {
        return 1;
    }
    if (!require(!NoxForge::AppletBackend::isAllowedAction(QStringLiteral("shell"), {QStringLiteral("rm -rf /")}, &reason),
                 "arbitrary shell action must be rejected")) {
        return 1;
    }
    if (!require(!NoxForge::AppletBackend::isAllowedAction(QStringLiteral("preset"), {QStringLiteral("apply"), QStringLiteral("../evil;id")}, &reason),
                 "unsafe preset name with path/shell characters must be rejected")) {
        return 1;
    }
    if (!require(!NoxForge::AppletBackend::isAllowedAction(QStringLiteral("accent"), {QStringLiteral("custom"), QStringLiteral("nothex")}, &reason),
                 "malformed hex accent must be rejected")) {
        return 1;
    }

    // 3. Verify QFileSystemWatcher state reading + async QProcess execution against temp mocks
    QTemporaryDir tmp;
    if (!require(tmp.isValid(), "QTemporaryDir must be valid")) {
        return 1;
    }
    const QString cfg = tmp.path() + QStringLiteral("/config");
    QDir().mkpath(cfg + QStringLiteral("/noxforge"));

    {
        QFile f(cfg + QStringLiteral("/kdeglobals"));
        if (!require(f.open(QIODevice::WriteOnly | QIODevice::Text), "open mock kdeglobals")) {
            return 1;
        }
        f.write("[General]\nColorScheme=NoxForgeObsidian\nAccentColor=#93C5FD\n[KDE]\nwidgetStyle=Union\n");
    }
    {
        QFile f(cfg + QStringLiteral("/kwinrc"));
        if (!require(f.open(QIODevice::WriteOnly | QIODevice::Text), "open mock kwinrc")) {
            return 1;
        }
        f.write("[org.kde.kdecoration2]\nlibrary=io.github.loofiboss.noxforge\ntheme=NoxForgeObsidian\n");
    }
    {
        QFile f(cfg + QStringLiteral("/noxforge/preferences.json"));
        if (!require(f.open(QIODevice::WriteOnly | QIODevice::Text), "open mock preferences.json")) {
            return 1;
        }
        f.write("{\"opacityPreset\":\"frost\",\"presets\":{\"night\":{},\"work\":{}}}\n");
    }

    const QString mockCtl = tmp.path() + QStringLiteral("/mock-ctl");
    const QString mockDoc = tmp.path() + QStringLiteral("/mock-doctor");
    if (!require(writeExecutable(mockCtl, QStringLiteral("#!/usr/bin/env sh\necho '{\"status\":\"ok\",\"args\":\"'\"$*\"'\"}'\n")),
                 "write mock ctl")) {
        return 1;
    }
    if (!require(writeExecutable(mockDoc, QStringLiteral("#!/usr/bin/env sh\necho '{\"status\":\"warning\",\"issues\":[{\"code\":\"palette-desynchronization\"}]}'\n")),
                 "write mock doctor")) {
        return 1;
    }

    NoxForge::AppletBackend backend(cfg, mockCtl, mockDoc);
    if (!require(backend.activeProfile() == QStringLiteral("obsidian"), "profile must be obsidian")) {
        return 1;
    }
    if (!require(backend.activeAccentHex() == QStringLiteral("#93C5FD") && backend.activeAccentKey() == QStringLiteral("ice"),
                 "accent must be Titanium Ice")) {
        return 1;
    }
    if (!require(backend.unionEnabled(), "widgetStyle=Union must set unionEnabled=true")) {
        return 1;
    }
    if (!require(backend.decorationMode() == QStringLiteral("kdecoration3"), "decorationMode must be kdecoration3")) {
        return 1;
    }
    if (!require(backend.opacityPreset() == QStringLiteral("frost"), "opacityPreset must be frost")) {
        return 1;
    }
    if (!require(backend.presetNames() == QStringList({QStringLiteral("night"), QStringLiteral("work")}),
                 "presetNames must be sorted")) {
        return 1;
    }

    // Exercise async doctor execution + serialized busy guard
    QEventLoop loop;
    bool finishedOk = false;
    QObject::connect(&backend, &NoxForge::AppletBackend::actionFinished, &loop,
                     [&](const QString &act, bool ok, const QString &) {
                         if (act == QStringLiteral("doctor")) {
                             finishedOk = ok;
                             loop.quit();
                         }
                     });
    if (!require(backend.refreshDoctor(), "refreshDoctor should launch")) {
        return 1;
    }
    if (!require(backend.busy(), "backend must report busy while doctor runs")) {
        return 1;
    }
    if (!require(!backend.switchProfile(QStringLiteral("graphite")), "concurrent action must be rejected while busy")) {
        return 1;
    }
    QTimer::singleShot(5000, &loop, &QEventLoop::quit);
    loop.exec();

    if (!require(finishedOk && !backend.busy(), "doctor action must finish cleanly")) {
        return 1;
    }
    if (!require(backend.doctorStatus() == QStringLiteral("warning") && backend.doctorIssueCount() == 1,
                 "doctor JSON status and issue count must be parsed")) {
        return 1;
    }

    // Exercise async switchProfile against mock-ctl
    bool switchOk = false;
    QEventLoop loop2;
    QObject::connect(&backend, &NoxForge::AppletBackend::actionFinished, &loop2,
                     [&](const QString &act, bool ok, const QString &) {
                         if (act == QStringLiteral("switch")) {
                             switchOk = ok;
                             loop2.quit();
                         }
                     });
    if (!require(backend.switchProfile(QStringLiteral("graphite")), "switchProfile should launch when idle")) {
        return 1;
    }
    QTimer::singleShot(5000, &loop2, &QEventLoop::quit);
    loop2.exec();
    if (!require(switchOk, "switchProfile mock must succeed")) {
        return 1;
    }

    std::cout << "applet_backend_probe passed (plugin, security allowlist, state watcher, async QProcess)\n";
    return 0;
}
