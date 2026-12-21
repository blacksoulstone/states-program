import csv, html, os, queue, re, tempfile, threading, webbrowser
import tkinter as tk
from urllib.request import Request, urlopen
from urllib.parse import urljoin, quote

def clean(value):
    value = re.sub(r'<(style|script)\b[^>]*>.*?</\1\s*>', '', value, flags=re.I | re.S)
    value = re.sub(r'<sup\b[^>]*>.*?</sup>', '', value, flags=re.I | re.S)
    value = re.sub(r'<(?:br\b[^>]*|/li)>', '; ', value, flags=re.I)
    value = re.sub(r'<[^>]+>', '', value)
    return re.sub(r'\s+', ' ', html.unescape(value)).strip(' ;')

def fetch(url):
    return urlopen(Request(quote(url, safe=":/?#[]@!$&'()*+,;=%"), headers={'User-Agent': 'Mozilla/5.0'}), timeout=20).read()

def article(url):
    page = fetch(url).decode('utf-8', 'replace')
    box = re.search(r'<table\b[^>]*class=["\'][^"\']*infobox[^"\']*["\'][^>]*>.*', page, re.I | re.S)
    born = ''
    if box:
        for row in re.findall(r'<tr\b[^>]*>.*?</tr>', box.group(), re.I | re.S):
            head = re.search(r'<th\b[^>]*>(.*?)</th>', row, re.I | re.S); cell = re.search(r'<td\b[^>]*>(.*?)</td>', row, re.I | re.S)
            if head and cell and clean(head.group(1)) == 'Born': born = clean(cell.group(1)); break
    parts = []
    parts = [clean(p) for p in re.findall(r'<p\b[^>]*>(.*?)</p>', page, re.I | re.S) if len(clean(p)) > 50]
    return born, '\n\n'.join(parts[:20])

def party_color(party): return '#1559a3' if 'democrat' in (party or '').lower() else '#a62020' if 'republican' in (party or '').lower() else '#333333'
def show_member(parent, item, photo_from_file):
    win = tk.Toplevel(parent); win.title(item['name']); win.geometry('700x600')
    tk.Label(win, text=item['name'] + ' — ' + item['role'] + ', ' + item['state'], fg=party_color(item.get('party', '')), font=('Segoe UI', 14, 'bold')).pack(pady=8)
    pic = tk.Label(win, text='Loading portrait...'); pic.pack()
    body = tk.Frame(win); body.pack(fill='both', expand=True, padx=12, pady=8)
    sb = tk.Scrollbar(body); sb.pack(side='right', fill='y')
    bio = tk.Text(body, wrap='word', yscrollcommand=sb.set, font=('Segoe UI', 10))
    bio.pack(side='left', fill='both', expand=True); sb.config(command=bio.yview)
    house = item['role'] == 'U.S. Representative'
    education = item.get('assumed' if house else 'education', '')
    education = re.sub(r'\)(?=[A-Z])', ') | ', education or '')
    work = item.get('education' if house else 'experience', '')
    static = (('Party: ' + item['party'] + '\n') if item.get('party') else '') + 'Education: ' + (education or 'Not available') + '\nPrior experience: ' + (work or 'Not available')
    tk.Button(win, text='Open Wikipedia article', command=lambda: webbrowser.open(item['url'])).pack(pady=4)
    def display(value):
        bio.config(state='normal'); bio.delete('1.0', 'end'); bio.insert('end', value); bio.config(state='disabled')
    display(static + '\n\nLoading biography and portrait from Wikipedia...')
    q = queue.Queue()
    def load():
        try: born, history = article(item['url'])
        except Exception: born, history = '', 'Biography unavailable. Check your internet connection.'
        try: image = fetch(urljoin('https://en.wikipedia.org/', item.get('photo', ''))) if item.get('photo') else b''
        except Exception: image = b''
        q.put((born, history, image))
    threading.Thread(target=load, daemon=True).start()
    def poll():
        if q.empty(): win.after(150, poll)
        else:
            born, history, image = q.get_nowait()
            display('Born: ' + (born or 'Not available') + '\n' + static + '\n\nHistory and background (Wikipedia):\n\n' + (history or 'Not available'))
            if image:
                path = ''
                try:
                    with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
                        f.write(image); path = f.name
                    pic.photo = photo_from_file(path); pic.config(image=pic.photo, text='')
                except Exception: pic.config(text='Portrait unavailable')
                finally:
                    if path and os.path.exists(path): os.unlink(path)
            else: pic.config(text='Portrait unavailable')
    win.after(150, poll)

def render_members(widget, row, base, photo_from_file):
    with (base / 'member_links.csv').open(encoding='utf-8-sig', newline='') as f:
        links = {(m['state'], m['name']): m for m in csv.DictReader(f)}
        for m in links.values():
            if m.get('role') == 'U.S. Representative':
                m['party'] = m.get('born', '')
    widget.config(state='normal'); widget.delete('1.0', 'end')
    i = 0
    for field, heading in (('us_senators', 'U.S. Senators'), ('us_house', 'U.S. House of Representatives')):
        widget.insert('end', heading + '\n')
        for name in row[field].split(';'):
            name = name.strip(); item = links.get((row['state'], name.split(':', 1)[-1].strip()))
            if item:
                tag = 'member' + str(i); i += 1
                widget.insert('end', name + '\n', (tag,))
                widget.tag_config(tag, foreground=party_color(item.get('party', '')), underline=True)
                widget.tag_bind(tag, '<Button-1>', lambda e, m=item: show_member(widget, m, photo_from_file))
                widget.tag_bind(tag, '<Enter>', lambda e: widget.config(cursor='hand2'))
                widget.tag_bind(tag, '<Leave>', lambda e: widget.config(cursor=''))
            else: widget.insert('end', name + '\n')
        widget.insert('end', '\n')
    widget.config(state='disabled'); widget.yview_moveto(0)
    
