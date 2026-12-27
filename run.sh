#!/usr/bin/env bash

set -ex
trap "rm -rf public resources/_gen" EXIT

cd "$(dirname "$0")"
# HUGO_VERSION (und weitere Einstellungen) aus .env laden
if [ -f .env ]; then
    set -a
    source .env
    set +a
fi
: "${HUGO_VERSION:?HUGO_VERSION fehlt in .env}"

# Eigene Module (GPX-Modul) immer direkt von GitHub holen, nicht über den
# Go-Proxy-Cache: so löst @main sofort den neuesten Commit auf.
export GOPRIVATE="github.com/karstenmueller/*"

update_hugo() {
    version=$(hugo version 2>/dev/null | sed 's/^.*v\([0-9][0-9]*[.][0-9][0-9]*[.][0-9][0-9]*\).*$/\1/')
    if [ "$version" != "$HUGO_VERSION" ]; then
        echo "Hugo version '$version' gets updated to '$HUGO_VERSION'"
        curl -fL -o /tmp/hugo.pkg https://github.com/gohugoio/hugo/releases/download/v${HUGO_VERSION}/hugo_${HUGO_VERSION}_darwin-universal.pkg
        sudo installer -pkg /tmp/hugo.pkg -target /
        hugo version
    fi
}

start_hugo() {
    pushd site || exit 1
    rm -rf public resources/_gen
    hugo mod clean 
    hugo mod get -u
    hugo mod get github.com/karstenmueller/hugo-gpx-module@main  # neuester Stand von main
    hugo mod tidy
    hugo server --watch --disableFastRender --cleanDestinationDir --forceSyncStatic --minify --logLevel info --buildDrafts=true --openBrowser=true
    popd
}

update_hugo
start_hugo
