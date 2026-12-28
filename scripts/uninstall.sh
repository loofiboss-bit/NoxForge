#!/usr/bin/env bash
set -euo pipefail

# Shared by the portable installer and uninstaller. Both scripts are included
# in source and portable archives.
portable_data_root() {
    local requested_root=${XDG_DATA_HOME:-${HOME}/.local/share}
    if [[ "${requested_root}" != /* ]]; then
        printf 'XDG_DATA_HOME must be a safe absolute path.\n' >&2
        return 1
    fi
    data_home=$(realpath -m -- "${requested_root}") || return 1
    if [[ "${data_home}" == "/" || ( -e "${data_home}" && ! -d "${data_home}" ) ]]; then
        printf 'XDG_DATA_HOME must be a safe absolute path.\n' >&2
        return 1
    fi
    manifest_relative="noxforge/.owned-files"
}

check_portable_target() {
    local relative="$1" target parent
    # Manifest records name only files inside the portable component roots.
    case "${relative}" in
        color-schemes/NoxForgeDark.colors|color-schemes/NoxForgeObsidian.colors|\
        konsole/NoxForge.colorscheme|konsole/NoxForgeObsidian.colorscheme|\
        org.kde.syntax-highlighting/themes/NoxForge.theme|\
        org.kde.syntax-highlighting/themes/NoxForgeObsidian.theme|\
        themes/NoxForge/*|themes/NoxForgeObsidian/*|\
        plasma/desktoptheme/io.github.loofiboss.noxforge.desktop/*|\
        plasma/desktoptheme/io.github.loofiboss.noxforge.obsidian.desktop/*|\
        plasma/look-and-feel/io.github.loofiboss.noxforge.desktop/*|\
        plasma/look-and-feel/io.github.loofiboss.noxforge.obsidian.desktop/*|\
        aurorae/themes/io.github.loofiboss.noxforge.desktop/*|\
        aurorae/themes/io.github.loofiboss.noxforge.obsidian.desktop/*|\
        kwin/tabbox/io.github.loofiboss.noxforge.desktop/*|\
        kwin/tabbox/io.github.loofiboss.noxforge.obsidian.desktop/*|\
        icons/NoxForge/*|icons/NoxForge-Cursors/*|sounds/NoxForge/*|\
        wallpapers/NoxForge/*|wallpapers/NoxForge-Quiet/*|\
        wallpapers/NoxForge-Ultrawide/*|wallpapers/NoxForge-Obsidian/*|\
        wallpapers/NoxForge-Obsidian-Ultrawide/*|\
        noxforge/terminals/*|noxforge/editors/*|noxforge/browsers/*|\
        noxforge/apps/*|noxforge/fastfetch/*|\
        noxforge/bin/noxforge-doctor|noxforge/bin/noxforge-opacity|\
        noxforge/bin/opacity_gui.py|noxforge/bin/noxforge-ctl|\
        noxforge/bin/control_center.py|noxforge/bin/noxforge_core.py|\
        noxforge/noxforge_core.py|noxforge/noxforge_lib/*|noxforge/manifest.json|noxforge/VERSION|\
        noxforge/.owned-files|union/styles/noxforge/*|union/styles/noxforge-rtl/*|\
        union/styles/noxforge-obsidian/*|union/styles/noxforge-obsidian-rtl/*)
            ;;
        *)
            printf 'Refusing unmanaged portable path: %s\n' "${relative}" >&2
            return 1
            ;;
    esac
    case "/${relative}/" in
        *'//'*|*'/../'*|*'/./'*|*$'\r'*|*$'\n'*)
            printf 'Refusing unsafe portable path: %s\n' "${relative}" >&2
            return 1
            ;;
    esac
    target="${data_home}/${relative}"
    if [[ -L "${target}" || ( -e "${target}" && ! -f "${target}" ) ]]; then
        printf 'Refusing portable target that is not a regular file: %s\n' "${target}" >&2
        return 1
    fi
    parent=${target%/*}
    while [[ "${parent}" != "${data_home}" ]]; do
        if [[ -L "${parent}" || ( -e "${parent}" && ! -d "${parent}" ) ]]; then
            printf 'Refusing unsafe portable target directory: %s\n' "${parent}" >&2
            return 1
        fi
        parent=${parent%/*}
    done
}

read_portable_manifest() {
    local relative manifest="${data_home}/${manifest_relative}"
    local -A seen=()
    previous_files=()
    check_portable_target "${manifest_relative}" || return 1
    [[ -f "${manifest}" ]] || return 0
    while IFS= read -r relative || [[ -n "${relative}" ]]; do
        check_portable_target "${relative}" || return 1
        if [[ "${relative}" != "${manifest_relative}" && ! ${seen["${relative}"]+seen} ]]; then
            previous_files+=("${relative}")
            seen["${relative}"]=true
        fi
    done < "${manifest}"
}

prune_portable_empty_dirs() {
    local rel_dir dir_path
    local -a owned_roots=(
        "noxforge"
        "themes/NoxForge"
        "themes/NoxForgeObsidian"
        "plasma/desktoptheme/io.github.loofiboss.noxforge.desktop"
        "plasma/desktoptheme/io.github.loofiboss.noxforge.obsidian.desktop"
        "plasma/look-and-feel/io.github.loofiboss.noxforge.desktop"
        "plasma/look-and-feel/io.github.loofiboss.noxforge.obsidian.desktop"
        "aurorae/themes/io.github.loofiboss.noxforge.desktop"
        "aurorae/themes/io.github.loofiboss.noxforge.obsidian.desktop"
        "kwin/tabbox/io.github.loofiboss.noxforge.desktop"
        "kwin/tabbox/io.github.loofiboss.noxforge.obsidian.desktop"
        "icons/NoxForge"
        "icons/NoxForge-Cursors"
        "sounds/NoxForge"
        "wallpapers/NoxForge"
        "wallpapers/NoxForge-Quiet"
        "wallpapers/NoxForge-Ultrawide"
        "wallpapers/NoxForge-Obsidian"
        "wallpapers/NoxForge-Obsidian-Ultrawide"
        "union/styles/noxforge"
        "union/styles/noxforge-rtl"
        "union/styles/noxforge-obsidian"
        "union/styles/noxforge-obsidian-rtl"
    )
    for rel_dir in "${owned_roots[@]}"; do
        dir_path="${data_home}/${rel_dir}"
        if [[ -d "${dir_path}" && ! -L "${dir_path}" ]]; then
            find -P "${dir_path}" -depth -type d -exec rmdir --ignore-fail-on-non-empty -- {} + 2>/dev/null || true
        fi
    done
}

uninstall_portable() {
    local user_mode=false dry_run=false lock_fd relative argument
    local -a previous_files
    for argument in "$@"; do
        case "${argument}" in
            --user) user_mode=true ;;
            --dry-run) dry_run=true ;;
            -h|--help) printf 'Usage: %s --user [--dry-run]\n' "${0##*/}"; return 0 ;;
            *) printf 'Unknown argument: %s\n' "${argument}" >&2; return 2 ;;
        esac
    done
    if [[ "${user_mode}" != true ]]; then
        printf 'Refusing uninstall without explicit --user mode.\n' >&2
        return 2
    fi
    portable_data_root || return 2
    if [[ -d "${data_home}" ]]; then
        exec {lock_fd}<"${data_home}"
        flock -x "${lock_fd}"
    fi
    read_portable_manifest
    if [[ ! -f "${data_home}/${manifest_relative}" ]]; then
        printf 'No NoxForge portable ownership manifest found. No files were removed.\n'
        return 0
    fi

    for relative in "${previous_files[@]}" "${manifest_relative}"; do
        if [[ "${dry_run}" == true ]]; then
            printf 'Would remove %s\n' "${data_home}/${relative}"
        else
            rm -f -- "${data_home}/${relative}"
        fi
    done
    if [[ "${dry_run}" == true ]]; then
        printf 'Dry run complete; no files or settings were changed.\n'
    else
        prune_portable_empty_dirs
        printf 'Removed only NoxForge-owned files. KDE settings were not changed.\n'
    fi
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    uninstall_portable "$@"
fi
