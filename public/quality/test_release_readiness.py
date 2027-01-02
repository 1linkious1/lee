import copy
import json
import unittest
from check_release_readiness import report

D = ["evidence_and_position","geometry_and_scale","material_and_weathering",
     "lighting_and_contact","aesthetic_review","integration_and_performance"]
BASE = {"base_version":"fixture","dimensions":D,"tasks":[{
    "id":"TEST_FIXTURE","name":"not a campus asset","status":"pass",
    "checks":{x:"pass" for x in D},
    "review_approvals":[{"reviewer_id":"fixture-a","decision":"approve","evidence_ref":"fixture"},
                        {"reviewer_id":"fixture-b","decision":"approve","evidence_ref":"fixture"}],
    "technical_validation":{"result":"pass","error_count":0,"model_sha256":"a"*64,"report_ref":"fixture"},
    "render_evidence":{"actual_render_ref":"fixture","source_reference":"fixture","same_scope_review_ref":"fixture"}
}], "cross_cutting_assets":[]}
class Readiness(unittest.TestCase):
    def test_fixture_pass_not_real_approval(self):
        self.assertTrue(report(BASE)["final_release_ready"])
    def test_white_model_no_review(self):
        j=copy.deepcopy(BASE);j["tasks"][0]["status"]="pending";j["tasks"][0]["checks"]["material_and_weathering"]="pending"
        self.assertFalse(report(j)["final_release_ready"])
    def test_duplicate_reviewer(self):
        j=copy.deepcopy(BASE);j["tasks"][0]["review_approvals"][1]["reviewer_id"]="fixture-a"
        self.assertFalse(report(j)["final_release_ready"])
    def test_missing_actual_render(self):
        j=copy.deepcopy(BASE);j["tasks"][0]["render_evidence"]={}
        self.assertFalse(report(j)["final_release_ready"])
    def test_technical_failure(self):
        j=copy.deepcopy(BASE);j["tasks"][0]["technical_validation"]["error_count"]=1
        self.assertFalse(report(j)["final_release_ready"])
    def test_scope_unknown(self):
        with self.assertRaises(ValueError):report(BASE,["UNKNOWN"])
if __name__=="__main__":unittest.main()
