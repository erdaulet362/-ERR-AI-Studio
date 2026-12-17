from unittest import TestCase
from unittest.mock import patch
from types import SimpleNamespace
from server import Job,run,ROLES

class RolesTest(TestCase):
 def test_role_dispatch(self):
  self.assertEqual(len(ROLES),15)
  reply=SimpleNamespace(json=lambda:{'choices':[{'message':{'content':'sample'}}]},extensions={'selected_model':'check'})
  with patch('server.gateway',return_value=reply) as handler:
   for name,instruction in ROLES.items():
    run('script',Job(model='check',mode=name,text='topic',lang='kk'))
    self.assertIn(instruction,handler.call_args.kwargs['messages'][0]['content'])
