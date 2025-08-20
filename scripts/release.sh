#!/bin/bash

# Seele Resource Management System - Release Script
# This script automates the release process including version bumping, tagging, and changelog updates

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="Seele Resource Management System"
VERSION_FILE="VERSION"
CHANGELOG_FILE="CHANGELOG.md"
PACKAGE_JSON="frontend/package.json"
PYPROJECT_TOML="backend/pyproject.toml"
DOCKER_COMPOSE="docker-compose.yml"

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
    echo "Usage: $0 [OPTIONS] <version_type>"
    echo ""
    echo "Version types:"
    echo "  major    - Increment major version (1.0.0 -> 2.0.0)"
    echo "  minor    - Increment minor version (1.0.0 -> 1.1.0)"
    echo "  patch    - Increment patch version (1.0.0 -> 1.0.1)"
    echo "  <version> - Set specific version (e.g., 1.2.3)"
    echo ""
    echo "Options:"
    echo "  -h, --help     Show this help message"
    echo "  -d, --dry-run  Show what would be done without making changes"
    echo "  -f, --force    Skip confirmation prompts"
    echo "  --no-tag       Don't create git tag"
    echo "  --no-push      Don't push changes to remote"
    echo ""
    echo "Examples:"
    echo "  $0 patch                    # Bump patch version"
    echo "  $0 minor --dry-run          # Preview minor version bump"
    echo "  $0 1.2.3 --force            # Set version to 1.2.3"
}

get_current_version() {
    if [[ -f "$VERSION_FILE" ]]; then
        cat "$VERSION_FILE" | tr -d '\n'
    else
        echo "0.0.0"
    fi
}

validate_version() {
    local version="$1"
    if [[ ! $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
        log_error "Invalid version format: $version (expected: x.y.z)"
        exit 1
    fi
}

increment_version() {
    local current="$1"
    local type="$2"
    
    IFS='.' read -ra VERSION_PARTS <<< "$current"
    local major=${VERSION_PARTS[0]}
    local minor=${VERSION_PARTS[1]}
    local patch=${VERSION_PARTS[2]}
    
    case $type in
        "major")
            echo "$((major + 1)).0.0"
            ;;
        "minor")
            echo "${major}.$((minor + 1)).0"
            ;;
        "patch")
            echo "${major}.${minor}.$((patch + 1))"
            ;;
        *)
            echo "$type"
            ;;
    esac
}

update_version_files() {
    local version="$1"
    local dry_run="$2"
    
    log_info "Updating version files to $version"
    
    if [[ "$dry_run" == "false" ]]; then
        # Update VERSION file
        echo "$version" > "$VERSION_FILE"
        log_success "Updated $VERSION_FILE"
        
        # Update package.json if exists
        if [[ -f "$PACKAGE_JSON" ]]; then
            sed -i.bak "s/\"version\": \"[^\"]*\"/\"version\": \"$version\"/g" "$PACKAGE_JSON"
            rm "${PACKAGE_JSON}.bak" 2>/dev/null || true
            log_success "Updated $PACKAGE_JSON"
        fi
        
        # Update pyproject.toml if exists
        if [[ -f "$PYPROJECT_TOML" ]]; then
            sed -i.bak "s/version = \"[^\"]*\"/version = \"$version\"/g" "$PYPROJECT_TOML"
            rm "${PYPROJECT_TOML}.bak" 2>/dev/null || true
            log_success "Updated $PYPROJECT_TOML"
        fi
        
        # Update docker-compose.yml image tags if exists
        if [[ -f "$DOCKER_COMPOSE" ]]; then
            sed -i.bak "s/seele-backend:[^\s]*/seele-backend:$version/g; s/seele-frontend:[^\s]*/seele-frontend:$version/g" "$DOCKER_COMPOSE"
            rm "${DOCKER_COMPOSE}.bak" 2>/dev/null || true
            log_success "Updated $DOCKER_COMPOSE"
        fi
    else
        log_info "[DRY RUN] Would update $VERSION_FILE to $version"
        [[ -f "$PACKAGE_JSON" ]] && log_info "[DRY RUN] Would update $PACKAGE_JSON"
        [[ -f "$PYPROJECT_TOML" ]] && log_info "[DRY RUN] Would update $PYPROJECT_TOML"
        [[ -f "$DOCKER_COMPOSE" ]] && log_info "[DRY RUN] Would update $DOCKER_COMPOSE"
    fi
}

update_changelog() {
    local version="$1"
    local dry_run="$2"
    local date=$(date +"%Y-%m-%d")
    
    log_info "Updating changelog for version $version"
    
    if [[ "$dry_run" == "false" ]]; then
        if [[ -f "$CHANGELOG_FILE" ]]; then
            # Replace [Unreleased] with version and date
            sed -i.bak "s/## \[Unreleased\]/## [$version] - $date/" "$CHANGELOG_FILE"
            
            # Add new Unreleased section
            sed -i.bak "/## \[$version\] - $date/i\\
## [Unreleased]\n" "$CHANGELOG_FILE"
            
            rm "${CHANGELOG_FILE}.bak" 2>/dev/null || true
            log_success "Updated $CHANGELOG_FILE"
        else
            log_warning "$CHANGELOG_FILE not found, skipping changelog update"
        fi
    else
        log_info "[DRY RUN] Would update $CHANGELOG_FILE"
    fi
}

run_tests() {
    local dry_run="$1"
    
    log_info "Running tests before release"
    
    if [[ "$dry_run" == "false" ]]; then
        if [[ -f "scripts/run_tests.py" ]]; then
            python scripts/run_tests.py --type unit
            log_success "Tests passed"
        else
            log_warning "Test script not found, skipping tests"
        fi
    else
        log_info "[DRY RUN] Would run tests"
    fi
}

create_git_tag() {
    local version="$1"
    local dry_run="$2"
    local no_tag="$3"
    
    if [[ "$no_tag" == "true" ]]; then
        log_info "Skipping git tag creation"
        return
    fi
    
    log_info "Creating git tag v$version"
    
    if [[ "$dry_run" == "false" ]]; then
        git add .
        git commit -m "chore: release version $version"
        git tag -a "v$version" -m "Release version $version"
        log_success "Created git tag v$version"
    else
        log_info "[DRY RUN] Would create git tag v$version"
    fi
}

push_changes() {
    local version="$1"
    local dry_run="$2"
    local no_push="$3"
    
    if [[ "$no_push" == "true" ]]; then
        log_info "Skipping git push"
        return
    fi
    
    log_info "Pushing changes to remote"
    
    if [[ "$dry_run" == "false" ]]; then
        git push origin main
        git push origin "v$version"
        log_success "Pushed changes and tag to remote"
    else
        log_info "[DRY RUN] Would push changes and tag to remote"
    fi
}

# Main script
main() {
    local version_type=""
    local dry_run="false"
    local force="false"
    local no_tag="false"
    local no_push="false"
    
    # Parse arguments
    while [[ $# -gt 0 ]]; do
        case $1 in
            -h|--help)
                show_usage
                exit 0
                ;;
            -d|--dry-run)
                dry_run="true"
                shift
                ;;
            -f|--force)
                force="true"
                shift
                ;;
            --no-tag)
                no_tag="true"
                shift
                ;;
            --no-push)
                no_push="true"
                shift
                ;;
            -*)
                log_error "Unknown option: $1"
                show_usage
                exit 1
                ;;
            *)
                version_type="$1"
                shift
                ;;
        esac
    done
    
    if [[ -z "$version_type" ]]; then
        log_error "Version type is required"
        show_usage
        exit 1
    fi
    
    # Check if we're in a git repository
    if ! git rev-parse --git-dir > /dev/null 2>&1; then
        log_error "Not in a git repository"
        exit 1
    fi
    
    # Check for uncommitted changes
    if [[ "$dry_run" == "false" ]] && [[ -n $(git status --porcelain) ]]; then
        log_error "There are uncommitted changes. Please commit or stash them first."
        exit 1
    fi
    
    # Get current version
    local current_version
    current_version=$(get_current_version)
    log_info "Current version: $current_version"
    
    # Calculate new version
    local new_version
    new_version=$(increment_version "$current_version" "$version_type")
    validate_version "$new_version"
    
    log_info "New version: $new_version"
    
    # Confirmation
    if [[ "$force" == "false" ]] && [[ "$dry_run" == "false" ]]; then
        echo -n "Proceed with release $new_version? [y/N]: "
        read -r response
        if [[ ! "$response" =~ ^[Yy]$ ]]; then
            log_info "Release cancelled"
            exit 0
        fi
    fi
    
    # Execute release steps
    log_info "Starting release process for $PROJECT_NAME v$new_version"
    
    run_tests "$dry_run"
    update_version_files "$new_version" "$dry_run"
    update_changelog "$new_version" "$dry_run"
    create_git_tag "$new_version" "$dry_run" "$no_tag"
    push_changes "$new_version" "$dry_run" "$no_push"
    
    if [[ "$dry_run" == "false" ]]; then
        log_success "Release $new_version completed successfully!"
        echo ""
        log_info "Next steps:"
        echo "  1. Verify the release on GitHub/GitLab"
        echo "  2. Update deployment environments"
        echo "  3. Notify team members"
        echo "  4. Update documentation if needed"
    else
        log_info "Dry run completed. Use --force to execute the release."
    fi
}

# Run main function
main "$@"