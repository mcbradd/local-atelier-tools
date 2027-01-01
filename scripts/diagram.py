"""Draw the stack in isometric coordinates, keeping line weights resolution independent."""
def diagram():
    parts = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 570 440" fill="none" stroke="#2046eb" stroke-linejoin="round">
    <defs>
      <linearGradient id="face" x2="1" y2="1"><stop stop-color="#fff"/><stop offset="1" stop-color="#b7ccff"/></linearGradient>
      <linearGradient id="edge"><stop stop-color="#234bff"/><stop offset="1" stop-color="#1129a3"/></linearGradient>
      <pattern id="pins" width="9" height="9" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1.25" fill="#244bfa" stroke="none"/></pattern>
    </defs>
    <g stroke-dasharray="4 5" opacity=".65"><path d="M78 120v205M438 120v205M258 14v411M30 322 493 86M30 95l465 235"/></g>''']
    add = parts.append
    def plate(y, size, thick, color, side):
        add(f'<g transform="translate(258 {y}) scale({size/180})" stroke-width="1.55">')
        add(f'<path fill="{side}" d="M-180 0v{thick}l180 92 180-92V0L0 92Z"/>')
        add(f'<path fill="{color}" d="M-180 0 0-92 180 0 0 92Z"/>')
        add(f'<path d="M0 92v{thick}" stroke="#97baff"/>')
        add('</g>')
    def plane(y):
        add(f'<g transform="matrix(1 .511 -1 .511 258 {y})">')
    plate(312,180,13,'#e5edff','url(#edge)')
    for y in range(308,286,-5):
        plate(y,170,3,'#f7fbff','#829eff')
    plane(288)
    add('<rect x="-80" y="-80" width="160" height="160" fill="url(#pins)"/>')
    add('</g>')
    plate(240,180,10,'url(#face)','url(#edge)')
    plane(240)
    for i in range(4):
        add(f'<g transform="rotate({90*i})">')
        for j in range(-6,7):
            x=j*6
            end=77-abs(j%4)*5
            add(f'<path d="M{x} 32v10l{j*4} {abs(j*4)}V{end}"/><circle cx="{x+j*4}" cy="{end}" r="1.8" fill="#fff"/>')
        add('<circle cx="73" cy="73" r="5"/><circle cx="73" cy="73" r="2"/>')
        add('</g>')
    add('</g>')
    plate(222,78,24,'#f4f7ff','#2046eb')
    plate(214,63,22,'#244bfa','#132d9c')
    plate(128,180,10,'url(#face)','#698cff')
    plane(128)
    add('<rect x="-83" y="-83" width="166" height="166"/><rect x="-78" y="-78" width="156" height="156" stroke-dasharray="2 4"/>')
    for i in range(4):
        add(f'<g transform="rotate({90*i})"><circle cx="69" cy="69" r="4" fill="white"/>')
        for j in range(-9,10):
            add(f'<path d="M{j*6} 46v21"/>')
        add('</g>')
    add('</g>')
    plate(108,102,26,'url(#edge)','#122692')
    plane(108)
    add('<path d="M-27-17-9 0-27 17M-3 18h30" stroke="white" stroke-width="6" fill="none"/></g>')
    for x,y,tx,ty,title in [(361,89,414,49,'01  CLI'),(402,244,453,206,'02  GRAPHS'),(365,365,425,388,'03  COMPUTE')]:
        add(f'<circle cx="{x}" cy="{y}" r="4" fill="#2046eb"/><path d="M{x} {y}L{tx} {ty}h17"/><text x="{tx+22}" y="{ty+4}" font-size="13" font-family="monospace" fill="#1234b3" stroke="none">{title}</text>')
    add('</svg>')
    return ''.join(parts)
