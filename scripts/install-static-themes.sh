#!/usr/bin/env bash
# Install a validated static tree without retaining assets from older deployments.
set -euo pipefail
set +x
umask 077
source_root="${1:?Staged repository required}"
target_root="${2:?Deployment directory required}"
[[ -d "$target_root" && ! -L "$target_root" ]] || { echo 'Invalid theme deployment target' >&2; exit 1; }
[[ -d "$target_root/keycloak" && ! -L "$target_root/keycloak" ]] || { echo 'Invalid Keycloak deployment directory' >&2; exit 1; }
[[ ! -L "$target_root/keycloak/themes" ]] || { echo 'Theme deployment target must not be a symlink' >&2; exit 1; }
backup_root="$target_root/.theme-backups"
[[ ! -L "$backup_root" ]] || { echo 'Theme backup directory must not be a symlink' >&2; exit 1; }
work="$(mktemp -d "$target_root/.theme-stage.XXXXXX")"
backup=''
cleanup() {
  status=$?
  # Restore the old tree if installing the replacement failed after backup.
  if [[ ! -e "$target_root/keycloak/themes" && -n "$backup" && -d "$backup" ]]; then
    mv -- "$backup" "$target_root/keycloak/themes"
  fi
  rm -rf -- "$work"
  exit "$status"
}
trap cleanup EXIT
mkdir -p "$work/scripts" "$work/keycloak"
cp -- "$source_root/scripts/normalize-theme-permissions.sh" "$work/scripts/"
cp -- "$source_root/keycloak/theme-assets.txt" "$work/keycloak/"
cp -a -- "$source_root/keycloak/themes" "$work/keycloak/"
# Validate before changing anything in the currently deployed tree.
bash "$work/scripts/normalize-theme-permissions.sh"
mkdir -p -- "$backup_root"
chmod 700 "$backup_root"
if [[ -e "$target_root/keycloak/themes" ]]; then
  [[ -d "$target_root/keycloak/themes" ]] || { echo 'Theme target must be a directory' >&2; exit 1; }
  backup="$backup_root/$(basename "$work")"
  mv -- "$target_root/keycloak/themes" "$backup"
fi
mv -- "$work/keycloak/themes" "$target_root/keycloak/themes"
echo 'Validated static themes installed; previous tree retained in .theme-backups'
