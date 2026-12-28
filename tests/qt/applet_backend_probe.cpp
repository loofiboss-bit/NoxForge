// SPDX-License-Identifier: MIT
#include "noxforgeappletbackend.h"

#include <QCoreApplication>
#include <QDir>
#include <QEventLoop>
#include <QFile>
#include <QPluginLoader>
#include <QQmlComponent>
#include <QQmlEngine>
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

    // 1. Verify QML extension plugin shared object loads cleanly AND QQmlEngine imports module via QML_IMPORT_PATH
    if (argc > 1) {
        QPluginLoader loader(QString::fromLocal8Bit(argv[1]));
        if (!require(loader.load(), "Qt 6 applet QML extension plugin must load cleanly")) {
            std::cerr << "Loader error: " << loader.errorString().toStdString() << "\n";
            return 1;
        }
        loader.unload();

        QQmlEngine engine;
        QQmlComponent comp(&engine);
        comp.setData(QByteArrayLiteral("import io.github.loofiboss.noxforge.applet 1.0\nAppletBackend {}\n"),
                     QUrl());
        if (!require(comp.status() == QQmlComponent::Ready, "QQmlEngine must import io.github.loofiboss.noxforge.applet via build-tree qmldir")) {
            std::cerr << "QML errors: " << comp.errorString().toStdString() << "\n";
            return 1;
        }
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
    if (!require(!NoxForge::AppletBackend::isAllowedAction(QStringLiteral("preset"), {QStringLiteral("apply"), QStringLiteral("--help")}, &reason),
                 "leading-dash preset name must be rejected")) {
        return 1;
    }
    if (!require(NoxForge::AppletBackend::isAllowedAction(QStringLiteral("opacity"), {QStringLiteral("--preset"), QStringLiteral("default")}),
                 "opacity --preset default should be allowed")) {
        return 1;
    }
    if (!require(NoxForge::AppletBackend::isAllowedAction(QStringLiteral("opacity"), {QStringLiteral("--preset"), QStringLiteral("original")}),
                 "opacity --preset original should be allowed")) {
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

    // Verify non-NoxForge kwinrc decoration library maps to "other" and "original" opacity normalizes to "default"
    {
        QFile f(cfg + QStringLiteral("/kwinrc"));
        if (!require(f.open(QIODevice::WriteOnly | QIODevice::Truncate | QIODevice::Text), "open kwinrc for Breeze test")) {
            return 1;
        }
        f.write("[org.kde.kdecoration2]\nlibrary=org.kde.breeze\n");
    }
    {
        QFile f(cfg + QStringLiteral("/noxforge/preferences.json"));
        if (!require(f.open(QIODevice::WriteOnly | QIODevice::Truncate | QIODevice::Text), "open preferences.json for original test")) {
            return 1;
        }
        f.write("{\"opacityPreset\":\"original\"}\n");
    }
    backend.reloadState();
    if (!require(backend.decorationMode() == QStringLiteral("other"), "Breeze decoration must report decorationMode=other")) {
        return 1;
    }
    if (!require(backend.opacityPreset() == QStringLiteral("default"), "original opacityPreset must normalize to default")) {
        return 1;
    }

    // Verify informational Doctor notes ("severity":"info") do not inflate doctorIssueCount
    const QString infoDoc = tmp.path() + QStringLiteral("/info-doctor");
    if (!require(writeExecutable(
                     infoDoc,
                     QStringLiteral("#!/usr/bin/env sh\necho '{\"status\":\"ok\",\"issues\":["
                                    "{\"code\":\"duplicate-customized\",\"severity\":\"info\"},"
                                    "{\"code\":\"duplicate-customized\",\"severity\":\"info\"}]}'\n")),
                 "write info-only doctor")) {
        return 1;
    }
    const QString usageErrCtl = tmp.path() + QStringLiteral("/usage-err-ctl");
    if (!require(writeExecutable(
                     usageErrCtl,
                     QStringLiteral("#!/usr/bin/env sh\nprintf 'usage: noxforge-ctl [-h] ...\\n  more usage\\nnoxforge-ctl: error: invalid option\\n' >&2\nexit 2\n")),
                 "write usage-err ctl")) {
        return 1;
    }
    NoxForge::AppletBackend infoBackend(cfg, usageErrCtl, infoDoc);
    QEventLoop infoLoop;
    QObject::connect(&infoBackend, &NoxForge::AppletBackend::actionFinished, &infoLoop, &QEventLoop::quit);
    infoBackend.refreshDoctor();
    QTimer::singleShot(3000, &infoLoop, &QEventLoop::quit);
    infoLoop.exec();
    if (!require(infoBackend.doctorStatus() == QStringLiteral("ok") && infoBackend.doctorIssueCount() == 0,
                 "info-severity Doctor entries must not increment doctorIssueCount")) {
        return 1;
    }

    QEventLoop errFmtLoop;
    QObject::connect(&infoBackend, &NoxForge::AppletBackend::actionFinished, &errFmtLoop, &QEventLoop::quit);
    infoBackend.setOpacityPreset(QStringLiteral("frost"));
    QTimer::singleShot(3000, &errFmtLoop, &QEventLoop::quit);
    errFmtLoop.exec();
    if (!require(infoBackend.lastError() == QStringLiteral("noxforge-ctl: error: invalid option"),
                 "usage block must be stripped to concise error line")) {
        std::cerr << "Actual sanitized error: " << infoBackend.lastError().toStdString() << "\n";
        return 1;
    }
    infoBackend.clearError();
    if (!require(infoBackend.lastError().isEmpty(), "clearError must reset lastError")) {
        return 1;
    }

    // Verify malformed Doctor JSON fails cleanly with single actionFinished signal & FailedToStart single emission
    const QString badDoc = tmp.path() + QStringLiteral("/bad-doctor");
    if (!require(writeExecutable(badDoc, QStringLiteral("#!/usr/bin/env sh\necho '{\"error\":\"broken\"}'\n")),
                 "write bad doctor")) {
        return 1;
    }
    NoxForge::AppletBackend errBackend(cfg, tmp.path() + QStringLiteral("/nonexistent-ctl"), badDoc);
    QSignalSpy badDocSpy(&errBackend, &NoxForge::AppletBackend::actionFinished);
    errBackend.refreshDoctor();
    QEventLoop errLoop;
    QObject::connect(&errBackend, &NoxForge::AppletBackend::actionFinished, &errLoop, &QEventLoop::quit);
    QTimer::singleShot(3000, &errLoop, &QEventLoop::quit);
    errLoop.exec();
    if (!require(badDocSpy.count() == 1 && !badDocSpy.at(0).at(1).toBool(), "Doctor JSON without status must fail cleanly once")) {
        return 1;
    }

    QSignalSpy missingBinSpy(&errBackend, &NoxForge::AppletBackend::actionFinished);
    const bool launchedMissing = errBackend.switchProfile(QStringLiteral("graphite"));
    QEventLoop failLoop;
    if (launchedMissing && missingBinSpy.isEmpty()) {
        QObject::connect(&errBackend, &NoxForge::AppletBackend::actionFinished, &failLoop, &QEventLoop::quit);
        QTimer::singleShot(3000, &failLoop, &QEventLoop::quit);
        failLoop.exec();
    }
    if (!require(missingBinSpy.count() == 1 && !missingBinSpy.at(0).at(1).toBool() && !errBackend.busy(),
                 "FailedToStart must emit actionFinished exactly once and clear busy")) {
        return 1;
    }

    // 4. V22.1 regressions: QFileSystemWatcher debounced reload, 0-byte transient JSON guard,
    //    #RRGGBB custom accent routing, and gui launch clearing stale m_lastError.
    {
        QFile pref(cfg + QStringLiteral("/noxforge/preferences.json"));
        if (!require(pref.open(QIODevice::WriteOnly | QIODevice::Truncate | QIODevice::Text),
                     "open preferences.json for live watcher test")) {
            return 1;
        }
        pref.write("{\"opacityPreset\":\"glass\",\"presets\":{\"coding\":{}}}\n");
        pref.close();

        QEventLoop watchLoop;
        QTimer::singleShot(250, &watchLoop, &QEventLoop::quit);
        watchLoop.exec();
        if (!require(backend.opacityPreset() == QStringLiteral("glass")
                         && backend.presetNames() == QStringList({QStringLiteral("coding")}),
                     "QFileSystemWatcher must debounce-reload updated preferences.json automatically")) {
            return 1;
        }

        // Transient 0-byte write must preserve previous valid opacityPreset & presetNames
        if (!require(pref.open(QIODevice::WriteOnly | QIODevice::Truncate | QIODevice::Text),
                     "truncate preferences.json for transient write guard test")) {
            return 1;
        }
        pref.close();
        QEventLoop guardLoop;
        QTimer::singleShot(250, &guardLoop, &QEventLoop::quit);
        guardLoop.exec();
        if (!require(backend.opacityPreset() == QStringLiteral("glass")
                         && backend.presetNames() == QStringList({QStringLiteral("coding")}),
                     "0-byte transient preferences.json write must preserve last known good state")) {
            return 1;
        }

        // #RRGGBB custom accent dispatch via setAccent()
        QString customOutput;
        QEventLoop customLoop;
        QObject::connect(&backend, &NoxForge::AppletBackend::actionFinished, &customLoop,
                         [&](const QString &act, bool ok, const QString &msg) {
                             if (act == QStringLiteral("accent") && ok) {
                                 customOutput = msg;
                                 customLoop.quit();
                             }
                         });
        if (!require(backend.setAccent(QStringLiteral("#22D3EE")),
                     "setAccent('#22D3EE') must route to accent custom #22D3EE")) {
            return 1;
        }
        QTimer::singleShot(3000, &customLoop, &QEventLoop::quit);
        customLoop.exec();
        if (!require(customOutput.contains(QStringLiteral("custom #22D3EE")),
                     "setAccent('#22D3EE') must pass 'custom #22D3EE' to noxforge-ctl")) {
            return 1;
        }

        // openControlCenter() must clear a stale lastError when detached launch succeeds
        NoxForge::AppletBackend guiBackend(cfg, mockCtl, badDoc);
        QEventLoop seedErrLoop;
        QObject::connect(&guiBackend, &NoxForge::AppletBackend::actionFinished, &seedErrLoop, &QEventLoop::quit);
        guiBackend.refreshDoctor();
        QTimer::singleShot(3000, &seedErrLoop, &QEventLoop::quit);
        seedErrLoop.exec();
        if (!require(!guiBackend.lastError().isEmpty(), "badDoc must seed non-empty lastError")) {
            return 1;
        }
        if (!require(guiBackend.openControlCenter(), "openControlCenter() must succeed with mock-ctl")) {
            return 1;
        }
        if (!require(guiBackend.lastError().isEmpty(), "openControlCenter() success must clear stale lastError")) {
            return 1;
        }
    }

    std::cout << "applet_backend_probe passed (plugin, QQmlEngine import, security allowlist, state watcher, QProcess lifecycle, v22.1 guards)\n";
    return 0;
}
