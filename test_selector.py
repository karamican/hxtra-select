"""Run python -m unittest test_selector. Set HX_STOMP_HXF to include real firmware checks."""
import os,unittest,hashlib
from pathlib import Path
from unittest.mock import patch
from selector import FLAGS,validate,create,features,ROOT
import patch_menu as pm,patch_amp as pa,build
class Selection(unittest.TestCase):
    def test_manifest(self):
        ui=(ROOT/'selector.html').read_text(encoding='utf8')
        for key in FLAGS:
            self.assertIn("['"+key[3:]+"','",ui)
        self.assertEqual(features.enabled(features.load(),{}),[])
        for m in features.load():
            for flag in features.flags(m):
                self.assertEqual(features.enabled(features.load(),{flag:'1'}),[m])
    def test_rules(self):
        def config(*args,n=2):
            return validate(dict(flags=args,slots=n,line='Stomp'))
        self.assertEqual(config(),(set(),0))
        self.assertRaises(ValueError,config,'HX_NUMBERS')
        self.assertRaises(ValueError,config,'HX_NAM','HX_GR',n=3)
        self.assertRaises(ValueError,config,'HX_UNSUPPORTED')
        self.assertEqual(config(*FLAGS)[1],2)
        self.assertEqual(config('HX_NAM',n=3)[1],3)
    @unittest.skipUnless(os.getenv('HX_STOMP_HXF'),'provide stock 3.80.0')
    def test_device_file(self):
        stock=Path(os.environ['HX_STOMP_HXF'])
        data=stock.read_bytes()
        self.assertIn(hashlib.md5(data).hexdigest(),build.STOCK_MD5)
        self.assertEqual(create(data,dict(flags=[],slots=0)),data)
        base=pa.load_l6ia_from_any(str(stock))[0]
        with patch.dict(os.environ,HX_ZIG='1'):
            for m in features.load():
                for f in features.flags(m):
                    if f not in FLAGS:continue
                    entries,enabled=pm.menu_entries(lambda i:pa.get_entry_swapped(base,i),env={f:'1'})
                    self.assertEqual(enabled,[m])
                    line=pm.Patch(entries[0],[],{}).read(0x28e24d14,24)
                    original=pm.Patch(pa.get_entry_swapped(base,0),[],{}).read(0x28e24d14,24)
                    self.assertEqual(line,b'v1.2.1'.ljust(24,b'\0') if f=='HX_BOOT_LINE' else original)
if __name__=='__main__':unittest.main()
