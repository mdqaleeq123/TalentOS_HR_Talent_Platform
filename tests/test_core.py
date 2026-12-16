"""Unit tests: python -m unittest discover -s tests -p test_core.py"""
import sys, tempfile, os, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server

class CoreTests(unittest.TestCase):
 def test_eight_agents(self):
  self.assertEqual(len(server.AGENTS),8)
  self.assertEqual([a[0] for a in server.AGENTS],[f'EMP-{i:02d}' for i in range(1,9)])
 def test_five_verticals(self):
  self.assertEqual(len(server.VERTICALS),5)
 def test_eight_blueprint_tables(self):
  with server.db() as c:
   actual={r['name'] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
   self.assertTrue(set(server.TABLE_NAMES).issubset(actual))
 def test_matching_ignores_name_and_age(self):
  track={'required_skills_vector':'["python", "sql", "docker"]'}
  good=server.match_skills({'parsed_cv_json':'{"skills": ["python", "sql"], "age": 30, "gender": "F", "name": "Test"}'},track)
  other=server.match_skills({'parsed_cv_json':'{"skills": ["python", "sql"], "age": 70, "gender": "M", "name": "Other"}'},track)
  self.assertEqual(good['score'],67)
  self.assertEqual(good['score'],other['score'])
  self.assertEqual(good['missing'],['docker'])
 def test_password_hash(self):
  salt='a'*32
  self.assertEqual(server.sha('SomePassword!',salt),server.sha('SomePassword!',salt))
  self.assertNotEqual(server.sha('SomePassword!',salt),server.sha('other',salt))
 def test_questions(self):
  self.assertEqual(len(server.make_questions('Data Analyst',['sql','python'])),5)

if __name__=='__main__':unittest.main()
