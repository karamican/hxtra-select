import patch_menu as pm
FLAG='HX_SHELF'
WEB='dsp'

def apply(p):
    m=p.module('src/m4/shelf_text.s')
    site=0x28d99d84
    p.expect(site,pm.bl(site,0x28dfe21c),'Global EQ slider call')
    p.put(site,pm.bl(site,m['shelf_text']),'Global EQ shelf label')
