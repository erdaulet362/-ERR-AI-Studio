import sys,os,unittest,hashlib,json,pathlib
src=pathlib.Path('../source').resolve()
def deny(event,args):
 if event in ('socket.connect','socket.getaddrinfo','subprocess.Popen','os.system'):raise RuntimeError(event)
sys.addaudithook(deny)
for area in json.load(open(src/'review_files.json')).values():
 for k,v in area.items():assert hashlib.sha256((src/k).read_bytes()).hexdigest()==v
sys.path.insert(0,str(src/'tests'))
r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['timing_test','clipper_test','planning_test','roles_test','router_test','ops_test','automation_test','foundation_test']))
sys.exit(not r.wasSuccessful())
