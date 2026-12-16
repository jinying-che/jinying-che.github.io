# Personal Blog

This project is used to generate the static Web site powered by [Hugo](https://gohugo.io/) and [hugo-theme-terminal](https://github.com/panr/hugo-theme-terminal)

Here is my [blog](https://jinying-che.github.io/)

## How to setup a website hosted by Github Page
1. create a repository in Github following [Github Pages](https://pages.github.com/)
2. choose a static site generators and theme accordingly (mine is mentioned at the beginning)
3. set up a CICD workflow for the web site deployment following [Hugo x Github Pages x Github Action](https://gohugo.io/hosting-and-deployment/hosting-on-github/) 

## How to post a new blog
1. `hugo new posts/path/xxx.md`
2. Edit the `xxx.md` 
3. Review the post locally by running `hugo server -D` and adjust if needed
4. push the changes to `main` branch which will trigger the **Github Action** automatically
5. check the [action workflow](https://github.com/jinying-che/jinying-che.github.io/actions) which is defined by [vps.yml](.github/workflows/vps.yml)

## Publish standalone HTML

Ask Codex to create or update a standalone HTML page and publish it. Codex saves
the file under `static/x/<slug>/index.html`, runs the publication checks, and
pushes to `main`. The existing VPS deployment publishes it automatically.
See the [standalone HTML publishing workflow](docs/html-publishing.md).
The guide includes the Nginx mapping for `https://chejinying.com/x/<slug>/`.

## Diagrams

Architecture and flow diagrams are Python generators under `diagrams/<key>/<name>/diagram.py`,
built with `scripts/diagram/svgkit.py` and rendered to PNG:

```bash
scripts/diagram/render.sh diagrams/<key>/<name> --publish   # -> static/images/<key>_<name>.png
```

Agents follow the [svg-diagram skill](.agents/skills/svg-diagram/SKILL.md); it also lists the
renderer and font setup for macOS and Debian.

## Comments

Post comments are powered by [giscus](https://giscus.app/) and stored in this
repository's GitHub Discussions.

Repository setup:

1. Enable GitHub Discussions.
2. Install the giscus GitHub App for this repository only.
3. Keep the repository and category IDs in `[params.comments]` in
   [config.toml](config.toml).
4. Keep allowed production and development origins in
   [giscus.json](giscus.json).

Set `hideComments = true` in a post's front matter to disable comments for that
post.

## How to deploy the website to vps manually 
```bash
# 1. local: build and send the `/public` folder to vps
hugo && rsync -avz --delete public/ ubuntu@aws:~/www/

# 2. vps: copy to nginx root folder in vps
sudo cp -r www/* /usr/share/nginx/html

# 3. vps: restart nginx (assume nginx is installed and configured)
sudo systemctl restart nginx
```

## Hugo 
- init hugo project: 
  ```
  hugo mod clean
  hugo mod get -u ./...
  hugo server
  ```

- How to install theme: [install-theme-as-hugo-module](https://github.com/panr/hugo-theme-terminal#install-theme-as-hugo-module)

## Reference
- Hugo
	- [Front Matter](https://gohugo.io/content-management/front-matter/#example)
	- [Hugo x Github Pages x Github Action](https://gohugo.io/hosting-and-deployment/hosting-on-github/)
	- Some [hugo-theme-terminal](https://github.com/panr/hugo-theme-terminal) Users:
		- https://skoula.cz/
		- https://mn3m.info/
- GitHub
	- [Pages](https://pages.github.com/)
	- [Action](https://docs.github.com/en/actions/quickstart)
	- [Events](https://docs.github.com/en/actions/using-workflows/events-that-trigger-workflows#push)
