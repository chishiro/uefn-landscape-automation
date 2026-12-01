from mcp_sim import SimulatedMcpClient, CapabilityReport, DetectionState

class Fake:
    def list_entities(self): return [{"id": "fake"}]
    def apply_sync_operations(self, operations, *, dry_run=True): return []
    def read_capability_report(self, capability): return CapabilityReport(capability, DetectionState.UNAVAILABLE, "fake")

def _contract(client):
    assert isinstance(client.list_entities(), list)
    assert isinstance(client.apply_sync_operations({"add": [], "update": [], "remove": []}), list)
    report = client.read_capability_report("x")
    assert report.capability == "x"

def test_simulated_contract(): _contract(SimulatedMcpClient({"x": "ok"}))
def test_fake_contract_different_capability_state(): _contract(Fake())
