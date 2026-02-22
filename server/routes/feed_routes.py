"""RSS and Sitemap feed routes."""

from xml.sax.saxutils import escape

from fastapi import APIRouter
from starlette.responses import Response as StarletteResponse

from config import settings
from models.recipe import Recipe

router = APIRouter(tags=["feeds"])


@router.get("/rss.xml")
async def rss_feed():
    site_url = settings.site_url

    recipes = (
        await Recipe.find(Recipe.published == True)
        .sort("-created_at")
        .limit(20)
        .to_list()
    )

    updated = (
        recipes[0].updated_at.isoformat() if recipes else ""
    )

    items = ""
    for r in recipes:
        pub_date = r.created_at.strftime("%a, %d %b %Y %H:%M:%S +0000")
        link = f"{site_url}/#recipe/{r.slug}"
        items += f"""
  <item>
    <title>{escape(r.title)}</title>
    <link>{link}</link>
    <description>{escape(r.summary or "")}</description>
    <pubDate>{pub_date}</pubDate>
    <guid>{link}</guid>
  </item>"""

    rss = f"""<?xml version="1.0" encoding="UTF-8" ?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
  <title>CultureVector Recipe Blog</title>
  <link>{site_url}</link>
  <description>Kitchen notes, plated with care.</description>
  <language>en</language>
  <lastBuildDate>{updated}</lastBuildDate>
  <atom:link href="{site_url}/rss.xml" rel="self" type="application/rss+xml" />
{items}
</channel>
</rss>"""

    return StarletteResponse(content=rss, media_type="application/rss+xml")


@router.get("/sitemap.xml")
async def sitemap():
    site_url = settings.site_url

    recipes = (
        await Recipe.find(Recipe.published == True)
        .sort("-updated_at")
        .to_list()
    )

    urls = f"""  <url>
    <loc>{site_url}/</loc>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>"""

    for r in recipes:
        lastmod = r.updated_at.strftime("%Y-%m-%d") if r.updated_at else ""
        urls += f"""
  <url>
    <loc>{site_url}/#recipe/{r.slug}</loc>
    <lastmod>{lastmod}</lastmod>
    <changefreq>monthly</changefreq>
    <priority>0.8</priority>
  </url>"""

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{urls}
</urlset>"""

    return StarletteResponse(content=xml, media_type="application/xml")
