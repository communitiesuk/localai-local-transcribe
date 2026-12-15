#!/bin/bash
# Run from inside the repository: ./reclone.sh
set -euo pipefail

stop() { printf '%s\n' "$*" >&2; exit 1; }
last_commit_date() {
    git log -1 --format=%cd --date='format-local:%Y-%m-%d %H:%M %Z' "refs/heads/$1" --
}

find_worktrees() {
    local field folder branch
    folders=() checked_out=()
    printf 'Checking folders and branches...\n'
    while IFS= read -r -d '' field; do
        case "$field" in
        'worktree '*) folder=${field#worktree } ;;
        'branch refs/heads/'*)
            branch=${field#branch refs/heads/}
            folders+=("$folder"); checked_out+=("$branch")
            ;;
        detached) stop "Changes in $folder are not on a branch. In that folder, run 'git switch -c my-saved-work' with an unused branch name, then retry." ;;
        locked*) stop "$folder is locked. If it is safe to move, run 'git worktree unlock' followed by the quoted folder path, then retry." ;;
        prunable*) stop "Git cannot find $folder. Reconnect its drive or restore the folder before retrying." ;;
        bare) stop "$folder stores history only. Run this from a regular clone that contains your project files." ;;
        END) break ;;
        esac
    done < <(git worktree list --porcelain -z && printf 'END\0')
    [[ $field == END ]] || stop 'Could not list the folders. Run this script from inside the repository using a current version of Git.'
    starting_worktree=$(git rev-parse --show-toplevel)
    main=${folders[0]}
    cd -- "$main"
    url=$(git config --get remote.origin.url) || stop "No server named origin is configured. Copy the clone URL from the repository page, then run 'git remote add origin URL' with that URL."
}

check_remote_branches() {
    local heads branches timestamp branch remote upstream target i last row
    heads=$(git ls-remote --heads origin | cut -f2) || stop 'Could not reach the server. Check your connection and Git sign-in, then retry.'
    branches=$(git for-each-ref --sort=-committerdate --format='%(committerdate:unix) %(refname:strip=2) %(upstream:remotename) %(upstream:remoteref)' refs/heads/)
    names=() targets=()
    missing_rows=()
    while read -r timestamp branch remote upstream; do
        target=$branch
        if [[ $remote == origin ]]; then target=${upstream#refs/heads/}; fi
        if ! grep -Fxq -- "refs/heads/$target" <<< "$heads"; then
            last=$(last_commit_date "$branch")
            if [[ $target == "$branch" ]]; then
                row="$branch (last commit: $last)"
            else
                row="$branch (last commit: $last; no origin/$target)"
            fi
            missing_rows+=("$timestamp"$'\t'"$row")
            for i in "${!checked_out[@]}"; do
                if [[ ${checked_out[i]} == "$branch" ]]; then checked_out[i]=''; fi
            done
            target=''
        fi
        names+=("$branch"); targets+=("$target")
    done <<< "$branches"
}

check_local_folders() {
    local i folder other edits
    latest_stash=$(git stash list -1 --format=%H)
    suffix=".before-cleanup-$(date +%Y%m%d-%H%M%S)"
    folders_with_edits=()
    for i in "${!folders[@]}"; do
        folder=${folders[i]}
        [[ -d $main/.git && ! -L $main/.git && -d $folder && ! -L $folder &&
           $folder != / && $HOME != "$folder" && $HOME != "$folder/"* &&
           ! -e $folder$suffix && ! -L $folder$suffix ]] || stop "Cannot safely move $folder aside. Nothing was replaced."
        for other in "${folders[@]}"; do
            [[ $folder != "$other/"* ]] || stop "$folder is inside another listed folder. Use 'git worktree move' to move it alongside $other before retrying."
        done
        edits=$(git -C "$folder" status --porcelain --untracked-files=no --ignore-submodules=none)
        if [[ -n $edits ]]; then folders_with_edits+=("$folder"); fi
    done
}

download_clean_clone() {
    tmp=$(mktemp -d "${main%/*}/.reclone.XXXXXXXX")
    phase=preparing
    trap cleanup EXIT
    trap 'exit 1' HUP INT TERM
    printf 'Downloading clean copy...\n'
    git clone --quiet --no-local --no-checkout -- "$url" "$tmp/new"
    git -C "$tmp/new" remote set-url origin "$url"
    default_ref=$(git -C "$tmp/new" symbolic-ref --quiet refs/remotes/origin/HEAD) ||
        stop 'The server has no default branch to check out. Set its default branch on the repository settings page, then retry. Nothing was replaced.'
    git -C "$tmp/new" checkout --quiet --detach "$default_ref"
}

check_for_unpushed_commits() {
    local branch last timestamp commit
    # Use the old checkout: its origin reflogs can still record tips from before a force-push.
    git for-each-ref --format='%(objectname)' refs/remotes/origin/ > "$tmp/origin-tips"
    if [[ -s $tmp/origin-tips ]]; then
        git reflog show --format=%H --remotes=origin >> "$tmp/origin-tips"
    fi
    sort -u "$tmp/origin-tips" | sed 's/^/^/' > "$tmp/exclude-pushed"

    for branch in "${names[@]}"; do
        { printf 'refs/heads/%s\n' "$branch"; cat "$tmp/exclude-pushed"; } |
            git rev-list --boundary --stdin > "$tmp/commits"
        [[ -s $tmp/commits ]] || continue

        # A boundary is a parent we excluded because it was reachable from a recorded server tip.
        last=$(last_commit_date "$branch")
        if ! grep -q '^-' "$tmp/commits"; then
            printf '%s (last commit: %s)\n' "$branch" "$last" >> "$tmp/unverified"
        else
            sed '/^-/d' "$tmp/commits" |
                git log --no-walk=unsorted --format='%ct%x09%cs  %h  %s' --stdin |
                while IFS=$'\t' read -r timestamp commit; do
                    printf '%s\t%s (last commit: %s): %s\n' "$timestamp" "$branch" "$last" "$commit"
                done >> "$tmp/unpushed-dated"
        fi
    done
    if [[ -s $tmp/unpushed-dated ]]; then
        LC_ALL=C sort -k1,1nr "$tmp/unpushed-dated" > "$tmp/unpushed"
    fi
}

prepare_clean_branches() {
    local i branch ref
    for i in "${!names[@]}"; do
        branch=${names[i]}
        if [[ -z ${targets[i]} ]]; then
            # A fresh clone creates a local default branch, even if its old namesake tracked a different branch.
            if [[ $branch == "${default_ref#refs/remotes/origin/}" ]]; then
                git -C "$tmp/new" branch -D -- "$branch" > /dev/null
            fi
            continue
        fi
        ref=refs/remotes/origin/${targets[i]}
        git -C "$tmp/new" branch --quiet --force --track "$branch" "$ref"
    done
    if [[ -n ${checked_out[0]} ]]; then git -C "$tmp/new" switch --quiet "${checked_out[0]}"; fi
    expected_commits=()
    for branch in "${checked_out[@]}"; do
        ref=$default_ref
        if [[ -n $branch ]]; then ref=refs/heads/$branch; fi
        expected_commits+=("$(git -C "$tmp/new" rev-parse --verify "${ref}^{commit}")")
    done
}

list_files_to_restore() {
    local i
    for i in "${!folders[@]}"; do
        git -C "${folders[i]}" ls-files -z --others --exclude=.mypy_cache --exclude=.ruff_cache \
            --exclude=.venv --exclude='*.pyc' --exclude=.next --exclude=node_modules > "$tmp/files.$i"
    done
}

show_group() {
    local title=$1 file=$2 cutoff=${3:-} count
    [[ -s $file ]] || return 0
    count=$(awk 'END {print NR}' "$file")
    printf '\n%s (%d)\n' "$title" "$count"
    if [[ -n $cutoff ]]; then
        awk -F '\t' -v cutoff="$cutoff" '
            $1 + 0 < cutoff { hidden++; next }
            { sub(/^[^\t]*\t/, ""); print "  " $0 }
            END { if (hidden) printf "  %d older than 14 days hidden\n", hidden }
        ' "$file"
    else
        head -n 3 "$file" | sed 's/^/  /'
        if (( count > 3 )); then printf '  ... and %d more\n' "$((count - 3))"; fi
    fi
}

confirm_replacement() {
    local answer i branch now cutoff
    now=$(date +%s)
    cutoff=$((now - 14 * 24 * 60 * 60))
    printf '\nFolders to replace\n'
    for i in "${!folders[@]}"; do
        branch=${checked_out[i]:-"${default_ref#refs/remotes/origin/} (no local branch)"}
        printf '  %s  [%s]\n' "${folders[i]}" "$branch"
    done
    if (( ${#missing_rows[@]} )); then printf '%s\n' "${missing_rows[@]}" > "$tmp/missing"; fi
    if (( ${#folders_with_edits[@]} )) || [[ -s $tmp/missing || -s $tmp/unpushed || -s $tmp/unverified ]]; then
        printf '\nwhat the cleanup will remove\n'
        printf 'If anything is unclear, ask the team before continuing.\n'
    fi
    if (( ${#folders_with_edits[@]} )); then
        printf '\nUncommitted changes found in:\n'
        printf '  %s\n' "${folders_with_edits[@]}"
    fi
    show_group "These branches are not on the remote, so they won't appear in the clean copy" "$tmp/missing" "$cutoff"
    if [[ -s $tmp/missing ]]; then
        printf "If you've already merged these branches, they may have been deleted automatically after merging. In that case, it's expected that they're no longer on the remote.\n"
    fi
    show_group 'May be left out: commits that might not have been pushed' "$tmp/unpushed" "$cutoff"
    show_group 'May be left out: work on branches where Git cannot verify what was pushed' "$tmp/unverified"
    if [[ -s $tmp/missing || -s $tmp/unpushed ]]; then
        printf '\nDo not push these commits: they are from the old, uncleaned history.\n'
    fi
    printf '\nBefore replacing anything, the script will create a backup of each original folder at:\n'
    show_backups
    if [[ -n $latest_stash ]]; then
        printf 'Your stashes will stay in the main repository backup. Run `git stash list` there before deleting it.\n'
    fi
    if (( ${#folders_with_edits[@]} )); then
        printf 'Your uncommitted changes will stay in the backups. They will not be applied to the clean copies.\n'
    fi
    printf 'Keep the backups until you have manually copied across any work you still need. Leave files removed by the cleanup in the backups.\n'
    printf '\nThe clean copy excludes the files and history removed by the cleanup. Your originals remain in the backups.\n'
    printf 'Untracked and ignored files are copied back (e.g. your dot-env will be preserved), except for these items:\n'
    printf '  .mypy_cache, .ruff_cache, .venv, *.pyc, .next, node_modules\n'
    printf 'Close editors and dev servers before continuing.\n'
    printf '\nCreate these backups and replace the local folders listed above with clean copies from the remote? [y/N] '
    read -r answer || answer=
    case "$answer" in y|Y|yes|YES) ;; *) stop 'Cancelled. Your folders have not changed.' ;; esac
}

show_backups() {
    local folder
    for folder in "${folders[@]}"; do printf '  %s%s\n' "$folder" "$suffix"; done
}

cleanup() {
    local status=$?
    if (( status )); then
        case "$phase" in
            replacing)
                printf '\nCould not finish installing and verifying the clean copies. Keep any backups at these paths:\n' >&2
                show_backups >&2 ;;
            restoring)
                printf '\nClean copies installed and verified. Some local files were not fully restored.\n' >&2
                printf 'Enter the clean copy: cd -- %q\n' "$starting_worktree" >&2
                printf 'Restart your IDE and reopen the project.\n' >&2
                printf 'Run `make install` again to reinstall the project dependencies.\n' >&2
                printf 'Keep these backups and recover any files you still need:\n' >&2
                show_backups >&2 ;;
        esac
    fi
    rm -rf -- "$tmp"
}

install_clean_clone() {
    local i folder
    phase=replacing
    cd -- "$tmp"
    for i in "${!folders[@]}"; do
        if (( i )); then git -C "$main" worktree move -- "${folders[i]}" "${folders[i]}$suffix"; fi
    done
    mv -- "$main" "$main$suffix"
    if (( ${#folders[@]} > 1 )); then git -C "$main$suffix" worktree repair; fi
    mv -- "$tmp/new" "$main"
    for (( i=1; i<${#folders[@]}; i++ )); do
        folder=${folders[i]}
        if [[ -n ${checked_out[i]} ]]; then
            git -C "$main" worktree add --quiet -- "$folder" "${checked_out[i]}"
        else
            git -C "$main" worktree add --quiet --detach -- "$folder" "$default_ref"
        fi
    done
}

can_copy() {
    local dest=$1 parent=${1%/*}
    [[ ! -e $dest && ! -L $dest ]] || return 1
    while [[ $parent != "$2" ]]; do
        [[ ! -L $parent && ( ! -e $parent || -d $parent ) ]] || return 1
        parent=${parent%/*}
    done
}
restore_local_files() {
    local i folder file src dest
    for i in "${!folders[@]}"; do
        folder=${folders[i]}
        while IFS= read -r -d '' file; do
            src=$folder$suffix/$file
            dest=$folder/$file
            if [[ $file != */ && ( -f $src || -L $src ) ]] && can_copy "$dest" "$folder"; then
                mkdir -p -- "${dest%/*}"
                cp -pP -- "$src" "$dest"
            else
                printf '%s\n' "$src" >> "$tmp/skipped"
            fi
        done < "$tmp/files.$i"
    done
    if [[ -s $tmp/skipped ]]; then
        show_group 'Items left in the backups instead of being copied' "$tmp/skipped" >&2
        return 1
    fi
}

verify_clean_checkouts() {
    local i folder actual
    for i in "${!folders[@]}"; do
        folder=${folders[i]}
        actual=$(git -C "$folder" rev-parse --verify 'HEAD^{commit}') ||
            stop "Could not read the commit in $folder. Keep the backups."
        [[ $actual == "${expected_commits[i]}" ]] ||
            stop "Unexpected commit in $folder: expected ${expected_commits[i]}, found $actual. Keep the backups."
    done
    git -C "$starting_worktree" log -1 --format='Verified clean commit: %h %s'
}

printf 'This script prepares a clean copy from the remote. Your current folders will be kept, and nothing is replaced until you confirm.\n'
find_worktrees
check_remote_branches
check_local_folders
download_clean_clone
check_for_unpushed_commits
prepare_clean_branches
list_files_to_restore
confirm_replacement
install_clean_clone
verify_clean_checkouts
phase=restoring
restore_local_files
phase=complete
printf '\nClean copies ready. Your terminal is still in the backup. Enter the clean copy:\n'
printf '  cd -- %q\n' "$starting_worktree"
printf 'Restart your IDE and reopen the project.\n'
printf 'Run `make install` again to reinstall the project dependencies.\n'
if (( ${#folders_with_edits[@]} )); then
    printf 'Your uncommitted changes were saved in the backups, not applied to the clean copies. Recover any edits you need before deleting these folders:\n'
else
    printf 'Check your files there before deleting these backups in Finder:\n'
fi
show_backups
