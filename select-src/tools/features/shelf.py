import patch_menu as pm
FLAG='HX_SHELF'
WEB='dsp'

def apply(p):
    m=p.module('src/m4/shelf_text.s')
    site=0x28d99d84
    p.expect(site,pm.bl(site,0x28dfe21c),'Global EQ slider call')
    p.put(site,pm.bl(site,m['shelf_text']),'Global EQ shelf label')
    # The two setting writers, individual reset and full reset.
    for site in (0x28e1f51c, 0x28e1f9c0, 0x28e1fc6c, 0x28e20042):
        p.expect(site, pm.bl(site, 0x28df35e8), 'Global EQ parameter send')
        p.put(site, pm.bl(site, m['shelf_send']), 'Global EQ Low Q marker')
