// SPDX-License-Identifier: MIT
#pragma once

#include <QDateTime>
#include <QFileSystemWatcher>
#include <QHash>
#include <QObject>
#include <QProcess>
#include <QString>
#include <QStringList>
#include <QTimer>

namespace NoxForge
{

class AppletBackend : public QObject
{
    Q_OBJECT

    Q_PROPERTY(QString activeProfile READ activeProfile NOTIFY stateChanged)
    Q_PROPERTY(QString activeAccentHex READ activeAccentHex NOTIFY stateChanged)
    Q_PROPERTY(QString activeAccentKey READ activeAccentKey NOTIFY stateChanged)
    Q_PROPERTY(QString decorationMode READ decorationMode NOTIFY stateChanged)
    Q_PROPERTY(bool unionEnabled READ unionEnabled NOTIFY stateChanged)
    Q_PROPERTY(QString opacityPreset READ opacityPreset NOTIFY stateChanged)
    Q_PROPERTY(QStringList presetNames READ presetNames NOTIFY stateChanged)
    Q_PROPERTY(QString doctorStatus READ doctorStatus NOTIFY stateChanged)
    Q_PROPERTY(int doctorIssueCount READ doctorIssueCount NOTIFY stateChanged)
    Q_PROPERTY(bool busy READ busy NOTIFY busyChanged)
    Q_PROPERTY(QString lastError READ lastError NOTIFY lastErrorChanged)
    Q_PROPERTY(QString ctlExecutable READ ctlExecutable CONSTANT)

public:
    explicit AppletBackend(const QString &configDirOverride = QString(),
                           const QString &ctlExecutableOverride = QString(),
                           const QString &doctorExecutableOverride = QString(),
                           QObject *parent = nullptr);
    ~AppletBackend() override;

    QString activeProfile() const { return m_activeProfile; }
    QString activeAccentHex() const { return m_activeAccentHex; }
    QString activeAccentKey() const { return m_activeAccentKey; }
    QString decorationMode() const { return m_decorationMode; }
    bool unionEnabled() const { return m_unionEnabled; }
    QString opacityPreset() const { return m_opacityPreset; }
    QStringList presetNames() const { return m_presetNames; }
    QString doctorStatus() const { return m_doctorStatus; }
    int doctorIssueCount() const { return m_doctorIssueCount; }
    bool busy() const { return m_busy; }
    QString lastError() const { return m_lastError; }
    QString ctlExecutable() const { return m_ctlExecutable; }

    Q_INVOKABLE void reloadState();
    Q_INVOKABLE bool runAction(const QString &action, const QStringList &args = {});
    Q_INVOKABLE bool switchProfile(const QString &profile);
    Q_INVOKABLE bool setAccent(const QString &accentKey);
    Q_INVOKABLE bool setOpacityPreset(const QString &preset);
    Q_INVOKABLE bool setDecorationMode(const QString &mode);
    Q_INVOKABLE bool setUnionEnabled(bool enabled);
    Q_INVOKABLE bool applyNamedPreset(const QString &name);
    Q_INVOKABLE bool runSafeRepair(bool dryRun = false);
    Q_INVOKABLE bool refreshDoctor();
    Q_INVOKABLE bool openControlCenter();
    Q_INVOKABLE void clearError();

    static bool isAllowedAction(const QString &action, const QStringList &args, QString *reason = nullptr);

Q_SIGNALS:
    void stateChanged();
    void busyChanged();
    void lastErrorChanged();
    void actionFinished(const QString &action, bool ok, const QString &output);

private:
    QString effectiveConfigDir() const;
    QString resolveExecutable(const QString &name, const QString &overridePath) const;
    void ensureWatchedPaths();
    bool hasWatchedFilesChanged();
    void setBusy(bool value);
    void setLastError(const QString &message);
    void detachProcess();
    void settleAction(const QString &action, bool ok, const QString &payloadOrError);
    void handleProcessFinished(int exitCode, QProcess::ExitStatus exitStatus);
    void handleProcessTimeout();

    QString m_configDirOverride;
    QString m_ctlExecutable;
    QString m_doctorExecutable;
    QFileSystemWatcher m_watcher;
    QHash<QString, QPair<QDateTime, qint64>> m_watchedStats;

    QString m_activeProfile = QStringLiteral("graphite");
    QString m_activeAccentHex = QStringLiteral("#A3FF47");
    QString m_activeAccentKey = QStringLiteral("lime");
    QString m_decorationMode = QStringLiteral("kdecoration3");
    bool m_unionEnabled = false;
    QString m_opacityPreset = QStringLiteral("default");
    QStringList m_presetNames;
    QString m_doctorStatus = QStringLiteral("unknown");
    int m_doctorIssueCount = 0;

    bool m_busy = false;
    bool m_actionSettled = true;
    QString m_lastError;
    QString m_currentAction;
    QProcess *m_process = nullptr;
    QTimer m_timeoutTimer;
    QTimer m_reloadDebounceTimer;
};

} // namespace NoxForge
