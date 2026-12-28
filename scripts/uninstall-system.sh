#!/usr/bin/env bash
set -euo pipefail

dry_run=false
system_mode=false
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
source_root=$(cd -- "${script_dir}/.." && pwd)
build_root=${NOXFORGE_BUILD_ROOT:-${source_root}/build/cmake}
manifest="${build_root}/install_manifest.txt"

usage() {
    printf 'Usage: %s --system [--dry-run]\n' "${0##*/}"
}

for argument in "$@"; do
    case "${argument}" in
        --system) system_mode=true ;;
        --dry-run) dry_run=true ;;
        -h|--help) usage; exit 0 ;;
        *) printf 'Unknown argument: %s\n' "${argument}" >&2; usage >&2; exit 2 ;;
    esac
done

if [[ "${system_mode}" != true ]]; then
    printf 'Refusing uninstall without explicit --system mode.\n' >&2
    exit 2
fi

system_root=${NOXFORGE_SYSTEM_ROOT:-}
if [[ -n "${system_root}" && ( "${system_root}" != /* || "${system_root}" == "/" ) ]]; then
    printf 'NOXFORGE_SYSTEM_ROOT must be a safe absolute staging path.\n' >&2
    exit 2
fi
if [[ "${build_root}" != /* || "${build_root}" == "/" ]]; then
    printf 'NOXFORGE_BUILD_ROOT must be a safe absolute build path.\n' >&2
    exit 2
fi
if [[ "${dry_run}" != true && -z "${system_root}" && ${EUID} -ne 0 ]]; then
    printf 'System uninstall requires root; rerun explicitly through your administrator tool.\n' >&2
    exit 2
fi

if [[ ! -f "${manifest}" && "${dry_run}" != true ]]; then
    printf 'Missing CMake install manifest; refusing an unscoped uninstall.\n' >&2
    exit 1
fi

if [[ "${dry_run}" == true ]]; then
    printf 'Would remove only paths recorded in %s below %s\n' "${manifest}" "${system_root:-<system root>}"
    printf 'Dry run complete; no files or settings were changed.\n'
    exit 0
fi

while IFS= read -r installed_path || [[ -n "${installed_path}" ]]; do
    [[ -n "${installed_path}" && "${installed_path}" == /* ]] || {
        printf 'Unsafe CMake manifest entry: %s\n' "${installed_path}" >&2
        exit 1
    }
    case "${installed_path}" in
        *'/../'*|*'/./'*|*'//'*)
            printf 'Unsafe CMake manifest entry: %s\n' "${installed_path}" >&2
            exit 1
            ;;
    esac
    case "${installed_path}" in
        /usr/lib/qt6/plugins/styles/libnoxforge6.so|\
        /usr/lib64/qt6/plugins/styles/libnoxforge6.so|\
        /usr/lib/qt6/plugins/org.kde.kdecoration3/io.github.loofiboss.noxforge.so|\
        /usr/lib64/qt6/plugins/org.kde.kdecoration3/io.github.loofiboss.noxforge.so|\
        /usr/lib/qt6/qml/io/github/loofiboss/noxforge/applet/*|\
        /usr/lib64/qt6/qml/io/github/loofiboss/noxforge/applet/*|\
        /usr/share/color-schemes/NoxForgeDark.colors|\
        /usr/share/color-schemes/NoxForgeObsidian.colors|\
        /usr/share/konsole/NoxForge.colorscheme|\
        /usr/share/konsole/NoxForgeObsidian.colorscheme|\
        /usr/share/themes/NoxForge/*|\
        /usr/share/themes/NoxForgeObsidian/*|\
        /usr/share/org.kde.syntax-highlighting/themes/NoxForge.theme|\
        /usr/share/org.kde.syntax-highlighting/themes/NoxForgeObsidian.theme|\
        /usr/share/noxforge/terminals/*|\
        /usr/share/noxforge/editors/*|\
        /usr/share/noxforge/browsers/*|\
        /usr/share/noxforge/apps/*|\
        /usr/share/noxforge/fastfetch/*|\
        /usr/share/union/styles/noxforge/*|\
        /usr/share/union/styles/noxforge-rtl/*|\
        /usr/share/union/styles/noxforge-obsidian/*|\
        /usr/share/union/styles/noxforge-obsidian-rtl/*|\
        /usr/share/plasma/desktoptheme/io.github.loofiboss.noxforge.desktop/*|\
        /usr/share/plasma/desktoptheme/io.github.loofiboss.noxforge.obsidian.desktop/*|\
        /usr/share/plasma/plasmoids/io.github.loofiboss.noxforge.applet/*|\
        /usr/share/aurorae/themes/io.github.loofiboss.noxforge.desktop/*|\
        /usr/share/aurorae/themes/io.github.loofiboss.noxforge.obsidian.desktop/*|\
        /usr/share/icons/NoxForge/*|\
        /usr/share/icons/NoxForge-Cursors/*|\
        /usr/share/sounds/NoxForge/*|\
        /usr/share/plasma/look-and-feel/io.github.loofiboss.noxforge.desktop/*|\
        /usr/share/plasma/look-and-feel/io.github.loofiboss.noxforge.obsidian.desktop/*|\
        /usr/share/kwin/tabbox/io.github.loofiboss.noxforge.desktop/*|\
        /usr/share/kwin/tabbox/io.github.loofiboss.noxforge.obsidian.desktop/*|\
        /usr/share/wallpapers/NoxForge/*|\
        /usr/share/wallpapers/NoxForge-Quiet/*|\
        /usr/share/wallpapers/NoxForge-Ultrawide/*|\
        /usr/share/wallpapers/NoxForge-Obsidian/*|\
        /usr/share/wallpapers/NoxForge-Obsidian-Ultrawide/*|\
        /usr/share/sddm/themes/NoxForge/*|\
        /usr/share/sddm/themes/NoxForgeObsidian/*|\
        /usr/bin/noxforge-doctor|\
        /usr/bin/noxforge-opacity|\
        /usr/bin/noxforge-ctl|\
        /usr/share/noxforge/noxforge_core.py|\
        /usr/share/noxforge/noxforge_lib/*|\
        /usr/share/noxforge/opacity_gui.py|\
        /usr/share/noxforge/control_center.py|\
        /usr/share/applications/io.github.loofiboss.noxforge.opacity.desktop|\
        /usr/share/applications/io.github.loofiboss.noxforge.controlcenter.desktop|\
        /usr/share/icons/hicolor/scalable/apps/io.github.loofiboss.noxforge.opacity.svg|\
        /usr/share/icons/hicolor/scalable/apps/noxforge-opacity.svg|\
        /usr/share/icons/hicolor/scalable/apps/io.github.loofiboss.noxforge.controlcenter.svg|\
        /usr/share/icons/hicolor/scalable/apps/noxforge-controlcenter.svg|\
        /usr/share/noxforge/VERSION|\
        /usr/share/noxforge/release-manifest.json|\
        /usr/share/man/man1/noxforge-doctor.1|\
        /usr/share/man/man1/noxforge-opacity.1|\
        /usr/share/man/man1/noxforge-ctl.1)
            ;;
        *)
            printf 'Refusing non-NoxForge manifest entry: %s\n' "${installed_path}" >&2
            exit 1
            ;;
    esac
    target="${system_root}${installed_path}"
    rm -f -- "${target}"
done < "${manifest}"

# Safely prune empty NoxForge-owned leaf directories without touching shared system roots.
owned_system_roots=(
    "/usr/lib/qt6/qml/io/github/loofiboss/noxforge/applet"
    "/usr/lib64/qt6/qml/io/github/loofiboss/noxforge/applet"
    "/usr/share/noxforge"
    "/usr/share/themes/NoxForge"
    "/usr/share/themes/NoxForgeObsidian"
    "/usr/share/union/styles/noxforge"
    "/usr/share/union/styles/noxforge-rtl"
    "/usr/share/union/styles/noxforge-obsidian"
    "/usr/share/union/styles/noxforge-obsidian-rtl"
    "/usr/share/plasma/desktoptheme/io.github.loofiboss.noxforge.desktop"
    "/usr/share/plasma/desktoptheme/io.github.loofiboss.noxforge.obsidian.desktop"
    "/usr/share/plasma/plasmoids/io.github.loofiboss.noxforge.applet"
    "/usr/share/aurorae/themes/io.github.loofiboss.noxforge.desktop"
    "/usr/share/aurorae/themes/io.github.loofiboss.noxforge.obsidian.desktop"
    "/usr/share/icons/NoxForge"
    "/usr/share/icons/NoxForge-Cursors"
    "/usr/share/sounds/NoxForge"
    "/usr/share/plasma/look-and-feel/io.github.loofiboss.noxforge.desktop"
    "/usr/share/plasma/look-and-feel/io.github.loofiboss.noxforge.obsidian.desktop"
    "/usr/share/kwin/tabbox/io.github.loofiboss.noxforge.desktop"
    "/usr/share/kwin/tabbox/io.github.loofiboss.noxforge.obsidian.desktop"
    "/usr/share/wallpapers/NoxForge"
    "/usr/share/wallpapers/NoxForge-Quiet"
    "/usr/share/wallpapers/NoxForge-Ultrawide"
    "/usr/share/wallpapers/NoxForge-Obsidian"
    "/usr/share/wallpapers/NoxForge-Obsidian-Ultrawide"
    "/usr/share/sddm/themes/NoxForge"
    "/usr/share/sddm/themes/NoxForgeObsidian"
)
for owned_dir in "${owned_system_roots[@]}"; do
    dir_path="${system_root}${owned_dir}"
    if [[ -d "${dir_path}" && ! -L "${dir_path}" ]]; then
        find -P "${dir_path}" -depth -type d -exec rmdir --ignore-fail-on-non-empty -- {} + 2>/dev/null || true
    fi
done

printf 'Removed only files from the NoxForge CMake install manifest. Settings were not changed.\n'
