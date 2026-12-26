import unittest
from camera_probe import compare, schema_summary


class ProbeTests(unittest.TestCase):
    def test_unchanged(self):
        result = compare([dict(cameraMode="top", cameraAttached=False)] * 5)
        self.assertEqual(result["changed"], [])
        self.assertEqual(result["oneTwoOneCandidates"], [])

    def test_repeat_without_raw_values(self):
        rows = [dict(target=x, cameraPosition={"x": i}) for i, x in
                enumerate(["private", "private", "one", "two", "one"])]
        result = compare(rows)
        self.assertEqual(result["oneTwoOneCandidates"], ["target"])
        self.assertNotIn("private", str(result))

    def test_request_schema(self):
        schema = {"properties": {"cameraMode": {}, "player": {"readOnly": True}}}
        post = {"requestBody": {"content": {"application/json": {
            "schema": {"$ref": "#/components/schemas/Render"}}}},
            "responses": {"properties": {"target": {}}}}
        spec = {"paths": {"/replay/render": {"post": post}, "/other": {}},
                "components": {"schemas": {"Render": schema}}}
        self.assertEqual(schema_summary(spec)["postCandidates"], ["cameraMode"])
