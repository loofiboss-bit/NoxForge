#!/usr/bin/env bash
set -euo pipefail

user_mode=false
dry_run=false
migrate=false
usage() { printf 'Usage: %s --user [--dry-run] [--migrate]\n' "${0##*/}"; }
for argument in "$@"; do
    case "${argument}" in
        --user) user_mode=true ;;
        --dry-run) dry_run=true ;;
        --migrate) migrate=true ;;
        -h|--help) usage; exit 0 ;;
        *) printf 'Unknown argument: %s\n' "${argument}" >&2; usage >&2; exit 2 ;;
    esac
done
if [[ "${user_mode}" != true ]]; then
    printf 'Refusing installation without explicit --user mode.\n' >&2
    exit 2
fi

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
# shellcheck source=scripts/uninstall.sh
source "${script_dir}/uninstall.sh"
portable_data_root || exit 2
source_root=$(cd -- "${script_dir}/.." && pwd)
portable_root="${source_root}"
has_bundle=false
[[ -d "${source_root}/components" ]] && has_bundle=true

declare -a source_paths target_paths
add_component() {
    source_paths+=("$1")
    target_paths+=("$2")
}
if [[ "${has_bundle}" == true ]]; then
    add_component "components/global-theme" "plasma/look-and-feel/io.github.loofiboss.noxforge.desktop"
    add_component "components/global-theme-obsidian" "plasma/look-and-feel/io.github.loofiboss.noxforge.obsidian.desktop"
    add_component "components/plasma-style" "plasma/desktoptheme/io.github.loofiboss.noxforge.desktop"
    add_component "components/plasma-style-obsidian" "plasma/desktoptheme/io.github.loofiboss.noxforge.obsidian.desktop"
    add_component "components/colors/NoxForgeDark.colors" "color-schemes/NoxForgeDark.colors"
    add_component "components/colors/NoxForgeObsidian.colors" "color-schemes/NoxForgeObsidian.colors"
    add_component "components/konsole/NoxForge.colorscheme" "konsole/NoxForge.colorscheme"
    add_component "components/konsole/NoxForgeObsidian.colorscheme" "konsole/NoxForgeObsidian.colorscheme"
    add_component "components/themes/NoxForge" "themes/NoxForge"
    add_component "components/themes/NoxForgeObsidian" "themes/NoxForgeObsidian"
    add_component "components/syntax/NoxForge.theme" "org.kde.syntax-highlighting/themes/NoxForge.theme"
    add_component "components/syntax/NoxForgeObsidian.theme" "org.kde.syntax-highlighting/themes/NoxForgeObsidian.theme"
    add_component "components/aurorae/io.github.loofiboss.noxforge.desktop" "aurorae/themes/io.github.loofiboss.noxforge.desktop"
    add_component "components/aurorae-obsidian/io.github.loofiboss.noxforge.obsidian.desktop" "aurorae/themes/io.github.loofiboss.noxforge.obsidian.desktop"
    add_component "components/icons/NoxForge" "icons/NoxForge"
    add_component "components/cursors/NoxForge-Cursors" "icons/NoxForge-Cursors"
    add_component "components/kwin-switcher" "kwin/tabbox/io.github.loofiboss.noxforge.desktop"
    add_component "components/sounds/NoxForge" "sounds/NoxForge"
    add_component "components/wallpapers/NoxForge" "wallpapers/NoxForge"
    add_component "components/wallpapers/NoxForge-Quiet" "wallpapers/NoxForge-Quiet"
    add_component "components/wallpapers/NoxForge-Ultrawide" "wallpapers/NoxForge-Ultrawide"
    add_component "components/wallpapers/NoxForge-Obsidian" "wallpapers/NoxForge-Obsidian"
    add_component "components/wallpapers/NoxForge-Obsidian-Ultrawide" "wallpapers/NoxForge-Obsidian-Ultrawide"
    add_component "components/terminals" "noxforge/terminals"
    add_component "components/editors/vscode" "noxforge/editors/vscode"
    add_component "components/editors/neovim" "noxforge/editors/neovim"
    add_component "components/editors/helix" "noxforge/editors/helix"
    add_component "components/editors/zed" "noxforge/editors/zed"
    add_component "components/browsers" "noxforge/browsers"
    add_component "components/apps" "noxforge/apps"
    add_component "components/fastfetch" "noxforge/fastfetch"
    add_component "components/union/styles/noxforge" "union/styles/noxforge"
    add_component "components/union/styles/noxforge-rtl" "union/styles/noxforge-rtl"
    add_component "components/union/styles/noxforge-obsidian" "union/styles/noxforge-obsidian"
    add_component "components/union/styles/noxforge-obsidian-rtl" "union/styles/noxforge-obsidian-rtl"
    add_component "components/kwin-switcher-obsidian" "kwin/tabbox/io.github.loofiboss.noxforge.obsidian.desktop"
else
    add_component "color-schemes/NoxForgeDark.colors" "color-schemes/NoxForgeDark.colors"
    add_component "color-schemes/NoxForgeObsidian.colors" "color-schemes/NoxForgeObsidian.colors"
    add_component "konsole/NoxForge.colorscheme" "konsole/NoxForge.colorscheme"
    add_component "konsole/NoxForgeObsidian.colorscheme" "konsole/NoxForgeObsidian.colorscheme"
    add_component "themes/NoxForge" "themes/NoxForge"
    add_component "themes/NoxForgeObsidian" "themes/NoxForgeObsidian"
    add_component "syntax/kate/NoxForge.theme" "org.kde.syntax-highlighting/themes/NoxForge.theme"
    add_component "syntax/kate/NoxForgeObsidian.theme" "org.kde.syntax-highlighting/themes/NoxForgeObsidian.theme"
    add_component "terminals" "noxforge/terminals"
    add_component "editors/vscode" "noxforge/editors/vscode"
    add_component "editors/neovim" "noxforge/editors/neovim"
    add_component "editors/helix" "noxforge/editors/helix"
    add_component "editors/zed" "noxforge/editors/zed"
    add_component "browsers" "noxforge/browsers"
    add_component "apps" "noxforge/apps"
    add_component "tools/fastfetch" "noxforge/fastfetch"
    add_component "union/styles/noxforge" "union/styles/noxforge"
    add_component "union/styles/noxforge-rtl" "union/styles/noxforge-rtl"
    add_component "union/styles/noxforge-obsidian" "union/styles/noxforge-obsidian"
    add_component "union/styles/noxforge-obsidian-rtl" "union/styles/noxforge-obsidian-rtl"
    add_component "plasma/desktoptheme/io.github.loofiboss.noxforge.desktop" "plasma/desktoptheme/io.github.loofiboss.noxforge.desktop"
    add_component "plasma/desktoptheme/io.github.loofiboss.noxforge.obsidian.desktop" "plasma/desktoptheme/io.github.loofiboss.noxforge.obsidian.desktop"
    add_component "aurorae/io.github.loofiboss.noxforge.desktop" "aurorae/themes/io.github.loofiboss.noxforge.desktop"
    add_component "aurorae/io.github.loofiboss.noxforge.obsidian.desktop" "aurorae/themes/io.github.loofiboss.noxforge.obsidian.desktop"
    add_component "icons/NoxForge" "icons/NoxForge"
    add_component "cursors/NoxForge-Cursors" "icons/NoxForge-Cursors"
    add_component "sounds/NoxForge" "sounds/NoxForge"
    add_component "look-and-feel/io.github.loofiboss.noxforge.desktop" "plasma/look-and-feel/io.github.loofiboss.noxforge.desktop"
    add_component "look-and-feel/io.github.loofiboss.noxforge.obsidian.desktop" "plasma/look-and-feel/io.github.loofiboss.noxforge.obsidian.desktop"
    add_component "kwin/tabbox/io.github.loofiboss.noxforge.desktop" "kwin/tabbox/io.github.loofiboss.noxforge.desktop"
    add_component "kwin/tabbox/io.github.loofiboss.noxforge.obsidian.desktop" "kwin/tabbox/io.github.loofiboss.noxforge.obsidian.desktop"
    add_component "wallpapers/NoxForge" "wallpapers/NoxForge"
    add_component "wallpapers/NoxForge-Quiet" "wallpapers/NoxForge-Quiet"
    add_component "wallpapers/NoxForge-Ultrawide" "wallpapers/NoxForge-Ultrawide"
    add_component "wallpapers/NoxForge-Obsidian" "wallpapers/NoxForge-Obsidian"
    add_component "wallpapers/NoxForge-Obsidian-Ultrawide" "wallpapers/NoxForge-Obsidian-Ultrawide"
fi

for index in "${!source_paths[@]}"; do
    source="${portable_root}/${source_paths[index]}"
    if [[ ! -e "${source}" ]]; then
        printf 'Missing source component: %s\n' "${source_paths[index]}" >&2
        exit 1
    fi
    if [[ -L "${source}" ]] || { [[ -d "${source}" ]] && find "${source}" -type l -print -quit | grep -q .; }; then
        printf 'Refusing package with symlinks: %s\n' "${source_paths[index]}" >&2
        exit 1
    fi
done

declare -a migration_sources migration_targets
if [[ "${migrate}" == true ]]; then
    for legacy in "${data_home}/NoxForge" "${data_home}/noxforge-components"; do
        [[ -d "${legacy}" ]] || continue
        if [[ -L "${legacy}" ]]; then
            printf 'Refusing symlinked legacy root: %s\n' "${legacy}" >&2
            exit 1
        fi
        printf 'Recognized legacy root for safe migration: %s\n' "${legacy}"
        for target in "${target_paths[@]}"; do
            candidate="${legacy}/${target}"
            [[ -e "${candidate}" ]] || continue
            if [[ -L "${candidate}" ]] || { [[ -d "${candidate}" ]] && find "${candidate}" -type l -print -quit | grep -q .; }; then
                printf 'Refusing symlinked legacy component: %s\n' "${candidate}" >&2
                exit 1
            fi
            migration_sources+=("${candidate}")
            migration_targets+=("${target}")
        done
    done
fi

stage_parent="${data_home}"
if [[ ! -d "${data_home}" ]]; then
    if [[ "${dry_run}" == true ]]; then
        stage_parent=${TMPDIR:-/tmp}
    else
        mkdir -p -- "${data_home}"
    fi
fi
if [[ -d "${data_home}" ]]; then
    exec {lock_fd}<"${data_home}"
    flock -x "${lock_fd}"
fi
declare -a previous_files
read_portable_manifest

stage=$(mktemp -d "${stage_parent}/.noxforge-install.XXXXXX")
payload="${stage}/payload"
backup="${stage}/backup"
declare -a touched_files=()
declare -A added_files=()
committed=false
rollback_install() {
    local relative target saved
    local restored=true
    for relative in "${touched_files[@]}"; do
        target="${data_home}/${relative}"
        saved="${backup}/${relative}"
        if [[ -f "${saved}" ]]; then
            mv -fT -- "${saved}" "${target}" || restored=false
        elif [[ ${added_files["${relative}"]+added} && ! -e "${payload}/${relative}" ]]; then
            rm -f -- "${target}" || restored=false
        fi
    done
    "${restored}"
}
cleanup() {
    local status=$?
    if [[ "${committed}" == true ]] || rollback_install; then
        rm -rf -- "${stage}"
    else
        printf 'Could not fully restore the previous installation. Recovery files are in %s\n' "${stage}" >&2
    fi
    exit "${status}"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP

copy_into_stage() {
    local source="$1"
    local relative="$2"
    local target="${payload}/${relative}"
    local file child child_target
    if [[ -d "${source}" ]]; then
        find "${source}" -type f -print0 | LC_ALL=C sort -z > "${stage}/source-files"
        while IFS= read -r -d '' file; do
            child="${file#"${source}"/}"
            child_target="${target}/${child}"
            [[ -d "${child_target%/*}" ]] || mkdir -p -- "${child_target%/*}"
            install -m 0644 -- "${file}" "${child_target}"
        done < "${stage}/source-files"
    else
        mkdir -p -- "${target%/*}"
        install -m 0644 -- "${source}" "${target}"
    fi
}
for index in "${!migration_sources[@]}"; do
    copy_into_stage "${migration_sources[index]}" "${migration_targets[index]}"
done
for index in "${!source_paths[@]}"; do
    copy_into_stage "${portable_root}/${source_paths[index]}" "${target_paths[index]}"
done

# When installing directly from a source checkout (without pre-built portable bundles),
# rewrite staged Look-and-Feel defaults to the portable Breeze + Aurorae contract.
rewrite_portable_defaults() {
    local file="$1"
    local aurorae_theme="$2"
    [[ -f "${file}" ]] || return 0
    local tmp_out="${file}.portable.tmp"
    awk -v deco_theme="${aurorae_theme}" '
        /^widgetStyle=NoxForge$/ {
            print "widgetStyle=Breeze"
            next
        }
        /^library=io\.github\.loofiboss\.noxforge$/ {
            print "library=org.kde.kwin.aurorae"
            next
        }
        /^theme=NoxForge(Obsidian)?$/ {
            print "theme=" deco_theme
            next
        }
        { print }
    ' "${file}" > "${tmp_out}"
    mv -f -- "${tmp_out}" "${file}"
    chmod 0644 -- "${file}"
}
if [[ "${has_bundle}" != true ]]; then
    rewrite_portable_defaults \
        "${payload}/plasma/look-and-feel/io.github.loofiboss.noxforge.desktop/contents/defaults" \
        "__aurorae__svg__io.github.loofiboss.noxforge.desktop"
    rewrite_portable_defaults \
        "${payload}/plasma/look-and-feel/io.github.loofiboss.noxforge.obsidian.desktop/contents/defaults" \
        "__aurorae__svg__io.github.loofiboss.noxforge.obsidian.desktop"
fi

mkdir -p "${payload}/noxforge/bin"
if [[ -f "${portable_root}/manifest.json" ]]; then
    install -m 0644 "${portable_root}/manifest.json" "${payload}/noxforge/manifest.json"
fi
if [[ -f "${portable_root}/VERSION" ]]; then
    install -m 0644 "${portable_root}/VERSION" "${payload}/noxforge/VERSION"
fi
if [[ -f "${portable_root}/bin/noxforge-doctor" ]]; then
    install -m 0755 "${portable_root}/bin/noxforge-doctor" "${payload}/noxforge/bin/noxforge-doctor"
else
    install -m 0755 "${source_root}/tools/noxforge-doctor" "${payload}/noxforge/bin/noxforge-doctor"
fi
if [[ -f "${portable_root}/bin/noxforge-opacity" ]]; then
    install -m 0755 "${portable_root}/bin/noxforge-opacity" "${payload}/noxforge/bin/noxforge-opacity"
elif [[ -f "${source_root}/tools/noxforge-opacity" ]]; then
    install -m 0755 "${source_root}/tools/noxforge-opacity" "${payload}/noxforge/bin/noxforge-opacity"
fi
if [[ -f "${portable_root}/bin/opacity_gui.py" ]]; then
    install -m 0755 "${portable_root}/bin/opacity_gui.py" "${payload}/noxforge/bin/opacity_gui.py"
elif [[ -f "${source_root}/tools/opacity_gui.py" ]]; then
    install -m 0755 "${source_root}/tools/opacity_gui.py" "${payload}/noxforge/bin/opacity_gui.py"
fi
if [[ -f "${portable_root}/bin/noxforge-ctl" ]]; then
    install -m 0755 "${portable_root}/bin/noxforge-ctl" "${payload}/noxforge/bin/noxforge-ctl"
elif [[ -f "${source_root}/tools/noxforge-ctl" ]]; then
    install -m 0755 "${source_root}/tools/noxforge-ctl" "${payload}/noxforge/bin/noxforge-ctl"
fi
if [[ -f "${portable_root}/bin/control_center.py" ]]; then
    install -m 0755 "${portable_root}/bin/control_center.py" "${payload}/noxforge/bin/control_center.py"
elif [[ -f "${source_root}/tools/control_center.py" ]]; then
    install -m 0755 "${source_root}/tools/control_center.py" "${payload}/noxforge/bin/control_center.py"
fi
if [[ -f "${portable_root}/bin/noxforge_core.py" ]]; then
    install -m 0755 "${portable_root}/bin/noxforge_core.py" "${payload}/noxforge/bin/noxforge_core.py"
    install -m 0644 "${portable_root}/bin/noxforge_core.py" "${payload}/noxforge/noxforge_core.py"
elif [[ -f "${source_root}/tools/noxforge_core.py" ]]; then
    install -m 0755 "${source_root}/tools/noxforge_core.py" "${payload}/noxforge/bin/noxforge_core.py"
    install -m 0644 "${source_root}/tools/noxforge_core.py" "${payload}/noxforge/noxforge_core.py"
fi
if [[ -d "${portable_root}/bin/noxforge_lib" ]]; then
    copy_into_stage "${portable_root}/bin/noxforge_lib" "noxforge/noxforge_lib"
elif [[ -d "${source_root}/tools/noxforge_lib" ]]; then
    copy_into_stage "${source_root}/tools/noxforge_lib" "noxforge/noxforge_lib"
fi
find "${payload}/noxforge/noxforge_lib" \( -name '__pycache__' -o -name '*.pyc' \) -exec rm -rf {} + 2>/dev/null || true
find "${payload}" -type f -printf '%P\0' | LC_ALL=C sort -z > "${stage}/files"
mapfile -d '' -t payload_files < "${stage}/files"
declare -A previous_owned=() candidate_owned=()
for relative in "${previous_files[@]}"; do
    previous_owned["${relative}"]=true
done
for relative in "${payload_files[@]}"; do
    check_portable_target "${relative}"
    if [[ -e "${data_home}/${relative}" && ! ${previous_owned["${relative}"]+owned} ]]; then
        printf 'Refusing to overwrite an unowned file: %s\n' "${data_home}/${relative}" >&2
        exit 1
    fi
    candidate_owned["${relative}"]=true
done
printf '%s\n' "${payload_files[@]}" "${manifest_relative}" | LC_ALL=C sort > "${payload}/${manifest_relative}"

stale_files=()
for relative in "${previous_files[@]}"; do
    if [[ ! ${candidate_owned["${relative}"]+owned} && -f "${data_home}/${relative}" ]]; then
        stale_files+=("${relative}")
    fi
done

if [[ "${dry_run}" == true ]]; then
    printf 'Would install %d owned files below %s\n' "${#payload_files[@]}" "${data_home}"
    printf 'Would remove %d obsolete owned files.\n' "${#stale_files[@]}"
    printf 'Dry run complete; no files or settings were changed.\n'
    exit 0
fi

for relative in "${payload_files[@]}" "${stale_files[@]}"; do
    target="${data_home}/${relative}"
    saved="${backup}/${relative}"
    touched_files+=("${relative}")
    if [[ -f "${target}" ]]; then
        [[ -d "${saved%/*}" ]] || mkdir -p -- "${saved%/*}"
        mv -fT -- "${target}" "${saved}"
    else
        added_files["${relative}"]=true
    fi
    if [[ -f "${payload}/${relative}" ]]; then
        [[ -d "${target%/*}" ]] || mkdir -p -- "${target%/*}"
        mv -fT -- "${payload}/${relative}" "${target}"
    fi
done

# The old manifest remains available throughout the transaction.
target="${data_home}/${manifest_relative}"
if [[ -f "${target}" ]]; then
    mkdir -p -- "${backup}/noxforge"
    cp -p -- "${target}" "${backup}/${manifest_relative}"
else
    added_files["${manifest_relative}"]=true
fi
touched_files+=("${manifest_relative}")
mv -fT -- "${payload}/${manifest_relative}" "${target}"
committed=true
printf 'Installed NoxForge portable components below %s. No KDE settings were changed.\n' "${data_home}"
printf 'Tip: Add NoxForge portable CLI tools (noxforge-ctl, noxforge-doctor, noxforge-opacity) to your PATH:\n'
printf '  export PATH="%s/noxforge/bin:%s"\n' "${data_home}" "\$PATH"
