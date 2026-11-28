"""Render only the 3D layout views (images/layout3d_*.pdf/.png).

Run from the repository root:
    python scripts/render3d.py
The full figure set, including these, comes from scripts/make_figures.py.
"""
from make_figures import MAPS, render_layout_3d


def main():
    for m in MAPS:
        render_layout_3d(m)
        print(f"wrote images/layout3d_{m}.pdf and .png")


if __name__ == "__main__":
    main()
