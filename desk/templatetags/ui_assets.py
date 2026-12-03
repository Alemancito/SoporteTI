from django import template
from django.contrib.staticfiles import finders
from django.templatetags.static import static

register = template.Library()
ASSETS = {
    "bootstrap.min.css": "https://cdn.jsdelivr.net/npm/bootstrap@5.3.8/dist/css/bootstrap.min.css",
    "bootstrap.bundle.min.js": "https://cdn.jsdelivr.net/npm/bootstrap@5.3.8/dist/js/bootstrap.bundle.min.js",
    "sweetalert2.min.css": "https://cdn.jsdelivr.net/npm/sweetalert2@11.26.25/dist/sweetalert2.min.css",
    "sweetalert2.all.min.js": "https://cdn.jsdelivr.net/npm/sweetalert2@11.26.25/dist/sweetalert2.all.min.js",
}

@register.simple_tag
def ui_asset(name):
    path = "vendor/" + name
    return static(path) if finders.find(path) else ASSETS[name]
