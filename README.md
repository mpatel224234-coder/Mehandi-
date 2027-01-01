# Shivani Mishra Mehndi Artist

A responsive static website for showcasing mehndi pattern concepts and receiving enquiries through WhatsApp.

## Website features
- Responsive layout for phones and computers
- 1,010 generated vector pattern variations across 10 categories
- Search and category filters
- Load-more gallery (48 cards at a time)
- Select one or more designs and send the selection to WhatsApp
- Direct WhatsApp enquiry links

## About the 1,010 designs
These are original, computer-generated vector pattern variations made in the browser from a procedural design template. They are design concepts/inspiration, not 1,010 photographs of completed henna work. Replace or supplement them with real portfolio photos only when Shivani has permission to publish those photos.

## Edit the website
- Main page: `index.html`
- Change the WhatsApp number in the `wa.me` links. Use country code +91 without the leading zero.
- Gallery categories and pattern generation are in the JavaScript near the bottom of `index.html`.
- Use images you own or have permission to publish. Do not copy Pinterest images without permission.

## Publish the site with Cloudflare Pages
This is a plain static HTML website; no paid AI builder or build command is needed.

1. Open the Cloudflare dashboard and sign in.
2. Go to Workers & Pages, choose Create application, then continue to Pages.
3. Choose Import an existing Git repository and connect GitHub.
4. Select `mpatel224234-coder/Mehandi-` and branch `main`.
5. Set the build command to `exit 0` (or leave it blank if the setup accepts that) and the build output directory to `/`.
6. Select Save and Deploy. Cloudflare will show the live `.pages.dev` URL after deployment.
7. Future commits pushed to `main` will automatically redeploy the site.

Cloudflare's Git integration requires the account owner to authorize the Cloudflare GitHub App and choose which repository it can access. No deployment is complete until the dashboard confirms success and provides the live URL.

## Current status
Source code is stored in this repository. Hosting has not yet been connected or deployed.
