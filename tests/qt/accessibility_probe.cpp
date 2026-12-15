// SPDX-License-Identifier: MIT
#include <QtGlobal>
#if QT_VERSION >= QT_VERSION_CHECK(6, 10, 0)
#include <QAccessibilityHints>
#endif
#include <QApplication>
#include <QFont>
#include <QGuiApplication>
#include <QJsonDocument>
#include <QJsonObject>
#include <QStyle>
#include <QStyleHints>
#include <QTextStream>

int main(int argc, char **argv)
{
    QApplication application(argc, argv);
    QString preferenceName = QStringLiteral("NoPreference");
    bool highContrastExposed = false;
#if QT_VERSION >= QT_VERSION_CHECK(6, 10, 0)
    const QAccessibilityHints *accessibility =
        QGuiApplication::styleHints()->accessibility();
    if (!accessibility)
        return 1;

    const Qt::ContrastPreference preference = accessibility->contrastPreference();
    switch (preference) {
    case Qt::ContrastPreference::NoPreference:
        preferenceName = QStringLiteral("NoPreference");
        break;
    case Qt::ContrastPreference::HighContrast:
        preferenceName = QStringLiteral("HighContrast");
        highContrastExposed = true;
        break;
    default:
        return 2;
    }
#endif

    if (!application.style()
        || application.style()->objectName().compare(
               QStringLiteral("NoxForge"), Qt::CaseInsensitive)
            != 0) {
        return 3;
    }

    const QJsonObject report{
        {QStringLiteral("contrastPreference"), preferenceName},
        {QStringLiteral("highContrastExposed"), highContrastExposed},
        {QStringLiteral("platform"), QGuiApplication::platformName()},
        {QStringLiteral("style"), application.style()->objectName()},
        {QStringLiteral("systemFont"), application.font().family()},
        {QStringLiteral("tabFocusBehavior"),
         static_cast<int>(QGuiApplication::styleHints()->tabFocusBehavior())},
    };
    QTextStream(stdout)
        << QJsonDocument(report).toJson(QJsonDocument::Compact) << '\n';
    return 0;
}
