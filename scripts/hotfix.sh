#!/bin/bash

# Seele Resource Management System - Hotfix Script
# This script automates the hotfix process for urgent production fixes

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="Seele Resource Management System"
MAIN_BRANCH="main"
DEVELOP_BRANCH="develop"
VERSION_FILE="VERSION"
CHANGELOG_FILE="CHANGELOG.md"

# Functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

show_usage() {
    echo "Usage: $0 [COMMAND] [OPTIONS]"
    echo ""
    echo "Commands:"
    echo "  start <hotfix_name>  - Start a new hotfix branch"
    echo "  finish               - Finish current hotfix and merge"
    echo "  abort                - Abort current hotfix"
    echo "  status               - Show current hotfix status"
    echo ""
    echo "Options:"
    echo "  -h, --help          Show this help message"
    echo "  -f, --force         Skip confirmation prompts"
    echo "  -v, --version <ver> Specify version for hotfix (auto-increment if not provided)"
    echo "  --no-push           Don't push changes to remote"
    echo "  --no-deploy         Don't trigger deployment"
    echo ""
    echo "Examples:"
    echo "  $0 start security-fix        # Start hotfix branch"
    echo "  $0 finish --version 1.0.1    # Finish with specific version"
    echo "  $0 status                     # Check current status"
}

get_current_version() {
    if [[ -f "$VERSION_FILE" ]]; then
        cat "$VERSION_FILE" | tr -d '\n'
    else
        echo "0.0.0"
    fi
}

increment_patch_version() {
    local current="$1"
    IFS='.' read -ra VERSION_PARTS <<< "$current"
    local major=${VERSION_PARTS[0]}
    local minor=${VERSION_PARTS[1]}
    local patch=${VERSION_PARTS[2]}
    echo "${major}.${minor}.$((patch + 1))"
}

validate_version() {
    local version="$1"
    if [[ ! $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
        log_error "Invalid version format: $version (expected: x.y.z)"
        exit 1
    fi
}

get_current_branch() {
    git branch --show-current
}

is_hotfix_branch() {
    local branch="$1"
    [[ $branch =~ ^hotfix/.+ ]]
}

check_git_status() {
    if ! git rev-parse --git-dir > /dev/null 2>&1; then
        log_error "Not in a git repository"
        exit 1
    fi
    
    if [[ -n $(git status --porcelain) ]]; then
        log_error "There are uncommitted changes. Please commit or stash them first."
        exit 1
    fi
}

start_hotfix() {
    local hotfix_name="$1"
    local force="$2"
    
    if [[ -z "$hotfix_name" ]]; then
        log_error "Hotfix name is required"
        exit 1
    fi
    
    check_git_status
    
    local current_branch
    current_branch=$(get_current_branch)
    
    if is_hotfix_branch "$current_branch"; then
        log_error "Already on hotfix branch: $current_branch"
        log_info "Use '$0 finish' to complete current hotfix or '$0 abort' to cancel"
        exit 1
    fi
    
    # Ensure we're on main branch and up to date
    log_info "Switching to $MAIN_BRANCH branch"
    git checkout "$MAIN_BRANCH"
    git pull origin "$MAIN_BRANCH"
    
    # Create hotfix branch
    local hotfix_branch="hotfix/$hotfix_name"
    log_info "Creating hotfix branch: $hotfix_branch"
    
    if [[ "$force" == "false" ]]; then
        echo -n "Start hotfix '$hotfix_name'? [y/N]: "
        read -r response
        if [[ ! "$response" =~ ^[Yy]$ ]]; then
            log_info "Hotfix cancelled"
            exit 0
        fi
    fi
    
    git checkout -b "$hotfix_branch"
    
    log_success "Hotfix branch '$hotfix_branch' created"
    log_info "You can now make your hotfix changes and commit them"
    log_info "When ready, run: $0 finish"
}

finish_hotfix() {
    local force="$1"
    local version="$2"
    local no_push="$3"
    local no_deploy="$4"
    
    check_git_status
    
    local current_branch
    current_branch=$(get_current_branch)
    
    if ! is_hotfix_branch "$current_branch"; then
        log_error "Not on a hotfix branch. Current branch: $current_branch"
        exit 1
    fi
    
    local hotfix_name
    hotfix_name=$(echo "$current_branch" | sed 's/hotfix\///')
    
    # Determine version
    local current_version
    current_version=$(get_current_version)
    
    if [[ -z "$version" ]]; then
        version=$(increment_patch_version "$current_version")
    fi
    
    validate_version "$version"
    
    log_info "Finishing hotfix: $hotfix_name"
    log_info "Current version: $current_version"
    log_info "New version: $version"
    
    if [[ "$force" == "false" ]]; then
        echo -n "Finish hotfix '$hotfix_name' with version $version? [y/N]: "
        read -r response
        if [[ ! "$response" =~ ^[Yy]$ ]]; then
            log_info "Hotfix finish cancelled"
            exit 0
        fi
    fi
    
    # Update version
    log_info "Updating version to $version"
    echo "$version" > "$VERSION_FILE"
    
    # Update changelog
    if [[ -f "$CHANGELOG_FILE" ]]; then
        local date=$(date +"%Y-%m-%d")
        log_info "Updating changelog"
        
        # Add hotfix entry to changelog
        sed -i.bak "/## \[Unreleased\]/a\\
\n## [$version] - $date\n\n### Fixed\n- Hotfix: $hotfix_name\n" "$CHANGELOG_FILE"
        rm "${CHANGELOG_FILE}.bak" 2>/dev/null || true
    fi
    
    # Commit changes
    git add .
    git commit -m "hotfix: $hotfix_name (v$version)"
    
    # Run tests
    log_info "Running tests"
    if [[ -f "scripts/run_tests.py" ]]; then
        python scripts/run_tests.py --type unit || {
            log_error "Tests failed. Aborting hotfix."
            exit 1
        }
    fi
    
    # Merge to main
    log_info "Merging to $MAIN_BRANCH"
    git checkout "$MAIN_BRANCH"
    git merge --no-ff "$current_branch" -m "Merge hotfix '$hotfix_name' (v$version)"
    
    # Create tag
    git tag -a "v$version" -m "Hotfix release $version: $hotfix_name"
    
    # Merge to develop
    log_info "Merging to $DEVELOP_BRANCH"
    git checkout "$DEVELOP_BRANCH"
    git pull origin "$DEVELOP_BRANCH"
    git merge --no-ff "$MAIN_BRANCH" -m "Merge hotfix '$hotfix_name' into develop"
    
    # Delete hotfix branch
    git branch -d "$current_branch"
    
    # Push changes
    if [[ "$no_push" == "false" ]]; then
        log_info "Pushing changes to remote"
        git push origin "$MAIN_BRANCH"
        git push origin "$DEVELOP_BRANCH"
        git push origin "v$version"
        git push origin --delete "$current_branch" 2>/dev/null || true
    fi
    
    # Trigger deployment
    if [[ "$no_deploy" == "false" ]]; then
        log_info "Triggering production deployment"
        if [[ -f "scripts/deploy-ci.sh" ]]; then
            ./scripts/deploy-ci.sh production
        else
            log_warning "Deployment script not found. Please deploy manually."
        fi
    fi
    
    log_success "Hotfix '$hotfix_name' completed successfully!"
    log_info "Version $version has been released"
    
    # Return to main branch
    git checkout "$MAIN_BRANCH"
}

abort_hotfix() {
    local force="$1"
    
    local current_branch
    current_branch=$(get_current_branch)
    
    if ! is_hotfix_branch "$current_branch"; then
        log_error "Not on a hotfix branch. Current branch: $current_branch"
        exit 1
    fi
    
    local hotfix_name
    hotfix_name=$(echo "$current_branch" | sed 's/hotfix\///')
    
    log_warning "Aborting hotfix: $hotfix_name"
    
    if [[ "$force" == "false" ]]; then
        echo -n "Are you sure you want to abort hotfix '$hotfix_name'? This will delete all changes. [y/N]: "
        read -r response
        if [[ ! "$response" =~ ^[Yy]$ ]]; then
            log_info "Abort cancelled"
            exit 0
        fi
    fi
    
    # Switch to main and delete hotfix branch
    git checkout "$MAIN_BRANCH"
    git branch -D "$current_branch"
    
    # Delete remote branch if it exists
    git push origin --delete "$current_branch" 2>/dev/null || true
    
    log_success "Hotfix '$hotfix_name' aborted"
}

show_status() {
    local current_branch
    current_branch=$(get_current_branch)
    
    log_info "Current branch: $current_branch"
    
    if is_hotfix_branch "$current_branch"; then
        local hotfix_name
        hotfix_name=$(echo "$current_branch" | sed 's/hotfix\///')
        
        log_info "Active hotfix: $hotfix_name"
        
        # Show commits in hotfix
        local commit_count
        commit_count=$(git rev-list --count "$MAIN_BRANCH..$current_branch")
        
        if [[ $commit_count -gt 0 ]]; then
            log_info "Commits in hotfix: $commit_count"
            echo ""
            git log --oneline "$MAIN_BRANCH..$current_branch"
        else
            log_info "No commits in hotfix yet"
        fi
        
        echo ""
        log_info "To finish hotfix: $0 finish"
        log_info "To abort hotfix: $0 abort"
    else
        log_info "No active hotfix"
        log_info "To start hotfix: $0 start <hotfix_name>"
    fi
    
    # Show current version
    local current_version
    current_version=$(get_current_version)
    log_info "Current version: $current_version"
}

# Main script
main() {
    local command=""
    local force="false"
    local version=""
    local no_push="false"
    local no_deploy="false"
    local hotfix_name=""
    
    # Parse arguments
    while [[ $# -gt 0 ]]; do
        case $1 in
            -h|--help)
                show_usage
                exit 0
                ;;
            -f|--force)
                force="true"
                shift
                ;;
            -v|--version)
                version="$2"
                shift 2
                ;;
            --no-push)
                no_push="true"
                shift
                ;;
            --no-deploy)
                no_deploy="true"
                shift
                ;;
            start|finish|abort|status)
                command="$1"
                shift
                ;;
            -*)
                log_error "Unknown option: $1"
                show_usage
                exit 1
                ;;
            *)
                if [[ "$command" == "start" ]] && [[ -z "$hotfix_name" ]]; then
                    hotfix_name="$1"
                else
                    log_error "Unexpected argument: $1"
                    show_usage
                    exit 1
                fi
                shift
                ;;
        esac
    done
    
    if [[ -z "$command" ]]; then
        log_error "Command is required"
        show_usage
        exit 1
    fi
    
    case $command in
        "start")
            start_hotfix "$hotfix_name" "$force"
            ;;
        "finish")
            finish_hotfix "$force" "$version" "$no_push" "$no_deploy"
            ;;
        "abort")
            abort_hotfix "$force"
            ;;
        "status")
            show_status
            ;;
        *)
            log_error "Unknown command: $command"
            show_usage
            exit 1
            ;;
    esac
}

# Run main function
main "$@"