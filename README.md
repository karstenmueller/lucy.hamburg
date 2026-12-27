# lucy.hamburg

Create site:
> hugo new site site

## Branches and deployment

- Work happens on `dev` (or on a branch merged into `dev`).
- `main` only changes through pull requests from `dev`; the `Build` check must pass.
- Merging into `main` deploys the site.
- Use merge commits, not squash, so that `dev` and `main` do not diverge.

~~~shell
git push origin dev
gh pr create --base main --head dev
~~~

## Hugo modules

Initialize the site:
> hugo mod init github.com/karstenmueller/lucy.hamburg

Configure theme and other dependencies in module.yaml (hint: no theme files under "themes/")
~~~yaml
disable: false

imports:
  - path: "github.com/nunocoracao/blowfish/v2"
  - path: "github.com/ravelzh/hugo-gpx-module"
~~~

Optional ("hugo server" will download automatically)
> hugo mod get github.com/nunocoracao/blowfish/v2
> hugo mod get github.com/ravelzh/hugo-gpx-module

Remove unused entries in go.mod and go.sum:
> hugo mod tidy

Update all modules:
> hugo mod get -u

## hugo

Create site:
~~~shell
hugo new site site
git clone https://github.com/adityatelange/hugo-PaperMod site/themes/PaperMod --depth=1
~~~

To avoid hassle with git submodule and enable CSS overrides:
~~~shell
rm -rf site/themes/PaperMod/.git
~~~


Create site/themes/PaperMod/assets/css/extended/override.css:
~~~css
:root {
    --line-height:1.1em;
    --post-width:960px;
    --monospace: monospace;
}
.main.post {
    --main-width:880px;
    position: relative;
	min-height: calc(100vh - var(--header-height) - var(--footer-height));
	max-width: calc(var(--main-width) + var(--gap) * 2);
	margin: auto;
    margin-right: 50px;
	padding: var(--content-gap)var(--gap)0;
}

.post-content {
	font-size: 14px;
    line-height: 1.2em;
	color: var(--content);
}
~~~~



Create first post:
~~~shell
cd site
mkdir -p content/en
hugo new content/en/about.md 
~~~


~~~shell
hugo server --buildDrafts
hugo server -D
~~~

## hugo modules

[https://github.com/ravelzh/hugo-gpx-module/tree/main)](https://github.com/ravelzh/hugo-gpx-module/tree/main)
See site/layout/shortcodes/gpx-map.html


## Images

A pre-commit hook limits photos over 1 MiB to 2000 px width and removes GPS data
before they are committed. Activate it once per clone:

~~~shell
./hooks/setup.sh
~~~

Files are overwritten in place, so keep originals outside this folder if you need them.

## terraform

Terraform files in directory "terraform".

~~~shell
terraform init
terraform validate
terraform plan
~~~

## Delete submodule

To remove a submodule you need to:

- Delete the relevant section from the .gitmodules file.
- Stage the .gitmodules changes git add .gitmodules
- Delete the relevant section from .git/config.
- Run "git rm --cached path_to_submodule" (no trailing slash).
- Run "rm -rf .git/modules/path_to_submodule" (no trailing slash).
- Commit git commit -m "Removed submodule "
- Delete the now untracked submodule files rm -rf path_to_submodule

## References

- https://github.com/lookscanned/lookscanned-blog/tree/main
- https://kpwn.de/2021/09/how-to-set-up-this-blog/
- https://github.com/reorx/hugo-PaperModX
- https://deuts.org/p/hugo-callouts/

## Google

- [Search Console](https://search.google.com/search-console?resource_id=sc-domain%3Alucy.hamburg)
- [Google Analytics](https://analytics.google.com/analytics/web/provision/?hl=de#/p488901006/reports/intelligenthome)
