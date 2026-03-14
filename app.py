import os, io, json, datetime, urllib.request, urllib.error, urllib.parse
from flask import Flask, request, jsonify, send_file, session
from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas as rl_canvas

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "pdfstudio-secret-2024")

BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
DATA_FILE  = os.path.join(BASE_DIR, "data", "library.json")
UPLOAD_DIR = os.path.join(BASE_DIR, "data", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'

# ── Data ──────────────────────────────────────────────────────────────────────
def load_lib():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f: return json.load(f)
    return {"categories":[], "files":[], "products":[]}

def save_lib(data):
    with open(DATA_FILE,"w") as f: json.dump(data, f, indent=2)

# ── Routes ────────────────────────────────────────────────────────────────────
@app.route("/")
def index(): return send_file(os.path.join(BASE_DIR,"index.html"))

@app.route("/api/library", methods=["GET"])
def get_library(): return jsonify(load_lib())

@app.route("/api/library", methods=["POST"])
def set_library(): save_lib(request.json); return jsonify({"ok":True})

@app.route("/api/upload", methods=["POST"])
def upload():
    f = request.files.get("file")
    if not f: return jsonify({"error":"no file"}), 400
    safe = "".join(c for c in f.filename if c.isalnum() or c in "._- ()").rstrip() or "file.pdf"
    dest = os.path.join(UPLOAD_DIR, safe)
    base, ext = os.path.splitext(dest)
    i = 1
    while os.path.exists(dest): dest=f"{base}_{i}{ext}"; i+=1
    f.save(dest)
    # Store relative path so it works on any server
    rel = os.path.relpath(dest, BASE_DIR)
    return jsonify({"path": rel, "absolute": dest})

@app.route("/api/proxy_pdf", methods=["POST"])
def proxy_pdf():
    """Server fetches a remote PDF and returns it — bypasses CORS/company blocks."""
    url = request.json.get("url","").strip()
    if not url: return jsonify({"error":"No URL"}), 400
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
        return send_file(io.BytesIO(data), mimetype="application/pdf")
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/validate_url", methods=["POST"])
def validate_url():
    url = request.json.get("url","").strip()
    if not url: return jsonify({"ok":False,"error":"No URL"}), 400
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA}, method="HEAD")
        with urllib.request.urlopen(req, timeout=10) as r:
            ct = r.headers.get("Content-Type","")
            size = r.headers.get("Content-Length","")
            size_mb = f"{int(size)/1024/1024:.1f} MB" if size.isdigit() else ""
            return jsonify({"ok":True,"isPdf":"pdf" in ct.lower() or url.lower().endswith(".pdf"),"size":size_mb})
    except:
        return jsonify({"ok":True,"isPdf":url.lower().endswith(".pdf"),"size":""})

# ── PDF helpers ───────────────────────────────────────────────────────────────
def fetch_pdf_bytes(file_entry):
    """Get PDF bytes from URL or local path."""
    url = file_entry.get("url","").strip()
    path = file_entry.get("path","").strip()
    # Resolve relative paths
    if path and not os.path.isabs(path):
        path = os.path.join(BASE_DIR, path)
    if url:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as resp:
            return io.BytesIO(resp.read())
    elif path and os.path.exists(path):
        with open(path,"rb") as f: return io.BytesIO(f.read())
    raise FileNotFoundError(f"No source: url={url} path={path}")

def draw_base(c, W, H):
    c.setFillColorRGB(1,1,1); c.rect(0,0,W,H,fill=1,stroke=0)
    bw=6; c.setFillColorRGB(0.67,0.67,0.67)
    c.rect(0,H-bw,W,bw,fill=1,stroke=0); c.rect(0,0,W,bw,fill=1,stroke=0)
    c.rect(0,0,bw,H,fill=1,stroke=0);    c.rect(W-bw,0,bw,H,fill=1,stroke=0)

def draw_text_block(c, W, H, label, title, subtitle):
    y = H-110
    if label:
        c.setFillColorRGB(0.83,0.0,0.10); c.setFont("Helvetica-Bold",11)
        c.drawString(40,y,label.upper()); y-=18
    c.setFillColorRGB(0.10,0.10,0.10)
    fs=46
    while fs>20 and c.stringWidth(title,"Helvetica-Bold",fs)>W-100: fs-=2
    words=title.split(); line1,line2=title,""
    if len(words)>2:
        mid=len(words)//2
        for split in range(mid,0,-1):
            l1=" ".join(words[:split])
            if c.stringWidth(l1,"Helvetica-Bold",fs)<=W-100:
                line1=l1; line2=" ".join(words[split:]); break
    c.setFont("Helvetica-Bold",fs); c.drawString(40,y-42,line1)
    if line2: c.drawString(40,y-42-(fs+8),line2); y-=(fs+8)
    if subtitle:
        c.setFillColorRGB(0.10,0.10,0.10); c.setFont("Helvetica-Bold",15)
        c.drawString(40,y-42-fs-28,subtitle)

def make_cover(cfg):
    buf=io.BytesIO(); c=rl_canvas.Canvas(buf,pagesize=A4); W,H=A4
    draw_base(c,W,H)
    draw_text_block(c,W,H,cfg.get("label",""),cfg.get("title","Document Package"),cfg.get("subtitle",""))
    c.setFillColorRGB(0.55,0.55,0.55); c.setFont("Helvetica",10)
    c.drawRightString(W-20,20,datetime.datetime.now().strftime("%B %d, %Y"))
    c.save(); buf.seek(0); return PdfReader(buf).pages[0]

def make_separator(cfg):
    buf=io.BytesIO(); c=rl_canvas.Canvas(buf,pagesize=A4); W,H=A4
    draw_base(c,W,H)
    draw_text_block(c,W,H,cfg.get("label",""),cfg.get("title","Section"),cfg.get("subtitle",""))
    c.save(); buf.seek(0); return PdfReader(buf).pages[0]

def make_toc(entries):
    buf=io.BytesIO(); c=rl_canvas.Canvas(buf,pagesize=A4); W,H=A4
    draw_base(c,W,H)
    c.setFillColorRGB(0.10,0.10,0.10); c.setFont("Helvetica-Bold",28)
    c.drawString(40,H-70,"Table of Contents")
    c.setFillColorRGB(0.83,0.0,0.10); c.rect(40,H-82,160,2,fill=1,stroke=0)
    y=H-115
    for entry in entries:
        if y<50: break
        level=entry.get("level",0); label=entry.get("label",""); pg=str(entry.get("page",""))
        x=40+level*20
        if level==0: c.setFont("Helvetica-Bold",13); c.setFillColorRGB(0.10,0.10,0.10)
        else:        c.setFont("Helvetica",12);      c.setFillColorRGB(0.35,0.35,0.35)
        c.drawString(x,y,label)
        c.setFont("Helvetica",11); c.setFillColorRGB(0.50,0.50,0.50); c.drawRightString(W-40,y,pg)
        fn="Helvetica-Bold" if level==0 else "Helvetica"; fs2=13 if level==0 else 12
        lw=c.stringWidth(label,fn,fs2); pw=c.stringWidth(pg,"Helvetica",11)
        c.setStrokeColorRGB(0.78,0.78,0.78); c.setDash(1,5)
        c.line(x+lw+8,y+3,W-40-pw-6,y+3); c.setDash(); y-=26
    c.save(); buf.seek(0); return PdfReader(buf).pages[0]

# ── Generate ──────────────────────────────────────────────────────────────────
@app.route("/api/generate", methods=["POST"])
def generate():
    body        = request.json
    build_list  = body.get("buildList",[])
    page_nums   = body.get("pageNums",True)
    pg_pos      = body.get("pgPosition","center")
    include_toc = body.get("includeToc",False)
    library     = body.get("library",{})
    errors      = []

    writer=PdfWriter(); toc_entries=[]; toc_idx=None; pg=1

    for item in build_list:
        t=item.get("type")
        if t=="cover":
            writer.add_page(make_cover(item)); pg+=1
        elif t=="toc_placeholder":
            toc_idx=len(writer.pages)
            writer.add_page(make_separator({"title":"Table of Contents"})); pg+=1
        elif t=="separator":
            writer.add_page(make_separator(item))
            toc_entries.append({"label":item.get("title","Section"),"page":pg,"level":0}); pg+=1
        elif t=="file":
            fid   = item.get("id")
            fdata = next((f for f in library.get("files",[]) if f["id"]==fid), None)
            if not fdata: continue
            fname = fdata.get("name","Document")
            toc_entries.append({"label":"  "+fname,"page":pg,"level":1})
            try:
                pdf_bytes = fetch_pdf_bytes(fdata)
                reader = PdfReader(pdf_bytes)
                for page in reader.pages: writer.add_page(page); pg+=1
            except Exception as e:
                errors.append(f"{fname}: {e}"); continue

    if include_toc and toc_idx is not None:
        writer.pages[toc_idx].merge_page(make_toc(toc_entries))

    if page_nums and writer.pages:
        total=len(writer.pages)
        for i,page in enumerate(writer.pages):
            pb=io.BytesIO(); cv=rl_canvas.Canvas(pb,pagesize=A4); W2,H2=A4
            cv.setFont("Helvetica",9); cv.setFillColorRGB(0.5,0.5,0.5)
            txt=f"{i+1}  /  {total}"; margin=30
            if pg_pos=="left":    cv.drawString(margin,16,txt)
            elif pg_pos=="right": cv.drawRightString(W2-margin,16,txt)
            else:                 cv.drawCentredString(W2/2,16,txt)
            cv.save(); pb.seek(0); page.merge_page(PdfReader(pb).pages[0])

    out=io.BytesIO(); writer.write(out); out.seek(0)
    resp=send_file(out,mimetype="application/pdf",as_attachment=True,download_name="output.pdf")
    if errors: resp.headers["X-PDF-Warnings"]="; ".join(errors[:5])
    return resp

if __name__=="__main__":
    port=int(os.environ.get("PORT",5050))
    print(f"\n  PDF Studio → http://localhost:{port}\n")
    app.run(host="0.0.0.0",port=port,debug=False)
