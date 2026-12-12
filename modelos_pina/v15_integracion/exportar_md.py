"""Export Tesis_v3_Unificada_EN.docx to Markdown so the .md says exactly what the Word file says.

The Markdown is produced from the regenerated Word file with pandoc (GitHub-flavoured Markdown,
equations as LaTeX). Each embedded picture that is byte-identical to a figure already in the
repository points to that file; the remaining pictures (those carried over from Tesis_v2) are
written once to respuesta_comite/Tesis_v3_media/.
"""
import glob
import hashlib
import os
import re
import shutil
import subprocess
import tempfile

HEADER = (
    "<!-- Generated from Tesis_v3_Unificada_EN.docx by v15_integracion/exportar_md.py "
    "(called from evolucionar_tesis_v3_completa.py). Do not edit by hand: change the generator "
    "and rebuild. -->\n\n"
)


def _md5(path):
    return hashlib.md5(open(path, "rb").read()).hexdigest()


def export_markdown(docx_path, md_path, repo_root, media_dirname="Tesis_v3_media"):
    out_dir = os.path.dirname(md_path)
    media_dir = os.path.join(out_dir, media_dirname)
    known = {}
    for pat in ("**/*.png", "**/*.jpg", "**/*.jpeg"):
        for f in glob.glob(os.path.join(repo_root, pat), recursive=True):
            if "/.git/" in f or f.startswith(media_dir + os.sep):
                continue
            known.setdefault(_md5(f), f)
    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, "thesis.md")
        subprocess.run(["pandoc", "-t", "gfm", "--wrap=none", f"--extract-media={tmp}", docx_path, "-o", raw],
                       check=True)
        text = open(raw, encoding="utf-8").read()
        if os.path.isdir(media_dir):
            shutil.rmtree(media_dir)
        mapping, copied = {}, 0
        for f in sorted(glob.glob(os.path.join(tmp, "media", "*"))):
            k = _md5(f)
            if k in known:
                target = known[k]
            else:
                os.makedirs(media_dir, exist_ok=True)
                target = os.path.join(media_dir, os.path.basename(f))
                shutil.copyfile(f, target)
                copied += 1
            mapping[f] = os.path.relpath(target, out_dir)
        for src in sorted(mapping, key=len, reverse=True):
            text = text.replace(src, mapping[src])
        if tmp in text:
            raise RuntimeError("unmapped temporary media path left in Markdown")
    text = re.sub(r"\n{3,}", "\n\n", text)
    with open(md_path, "w", encoding="utf-8") as fh:
        fh.write(HEADER + text)
    return dict(md_chars=len(text), pictures=len(mapping), pictures_reused=len(mapping) - copied,
                pictures_copied=copied)
