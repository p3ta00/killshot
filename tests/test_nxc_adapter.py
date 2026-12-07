from pathlib import Path

import pytest

from killshot_execution import ExecutionResult, StageRequest
from killshot_nxc_adapter import NxcConnectionAdapter, UnsupportedProviderTranslation
from killshot_nxc_catalog import build_nxc_routing_report, classify_nxc_module_source


class RecordingExecutionProvider:
    def __init__(self):
        self.requests = []

    def execute(self, request):
        self.requests.append(request)
        return ExecutionResult(output="provider output", returncode=0)


class RecordingStageProvider:
    def __init__(self):
        self.requests = []

    def stage(self, request: StageRequest):
        self.requests.append(request)


class NativeConnection:
    marker = "native-marker"

    def search(self, *args, **kwargs):
        return ("native-search", args, kwargs)

    def execute(self, *args, **kwargs):
        return ("native-execute", args, kwargs)

    def upload_file(self, *args, **kwargs):
        return ("native-upload", args, kwargs)


def test_adapter_delegates_unknown_and_protocol_specific_operations_unchanged():
    native = NativeConnection()
    adapter = NxcConnectionAdapter(native, execution_provider=RecordingExecutionProvider())

    assert adapter.marker == "native-marker"
    assert adapter.search("(cn=*)", attributes=["cn"]) == (
        "native-search", ("(cn=*)",), {"attributes": ["cn"]}
    )


def test_adapter_routes_execute_and_powershell_through_execution_provider():
    provider = RecordingExecutionProvider()
    adapter = NxcConnectionAdapter(NativeConnection(), execution_provider=provider)

    assert adapter.execute("whoami") is None
    assert adapter.ps_execute("Get-Date", get_output=True) == "provider output"
    assert adapter.powershell("Get-Host", get_output=True) == "provider output"
    assert adapter.execute_ps("Get-Location", get_output=True) == "provider output"
    assert [request.command for request in provider.requests] == [
        "whoami", "Get-Date", "Get-Host", "Get-Location"
    ]
    assert [request.powershell for request in provider.requests] == [False, True, True, True]


def test_adapter_fails_closed_when_execute_arguments_cannot_be_translated():
    adapter = NxcConnectionAdapter(NativeConnection(), execution_provider=RecordingExecutionProvider())

    with pytest.raises(UnsupportedProviderTranslation, match="methods"):
        adapter.execute("whoami", methods=["wmiexec"])
    with pytest.raises(UnsupportedProviderTranslation, match="positional"):
        adapter.execute("whoami", True, "extra")


def test_adapter_routes_semantically_compatible_upload_and_rejects_bytes():
    staging = RecordingStageProvider()
    adapter = NxcConnectionAdapter(NativeConnection(), stage_provider=staging)

    assert adapter.upload_file(Path("tool.exe"), r"C:\\Temp\\tool.exe") is None
    assert staging.requests == [StageRequest(Path("tool.exe"), r"C:\\Temp\\tool.exe")]
    with pytest.raises(UnsupportedProviderTranslation, match="filesystem path"):
        adapter.upload_file(b"raw bytes", r"C:\\Temp\\tool.exe")


def test_missing_provider_preserves_native_behavior():
    native = NativeConnection()
    adapter = NxcConnectionAdapter(native)

    assert adapter.execute("whoami", methods=["wmiexec"]) == (
        "native-execute", ("whoami",), {"methods": ["wmiexec"]}
    )
    assert adapter.upload_file("tool.exe", "remote") == (
        "native-upload", ("tool.exe", "remote"), {}
    )


def test_ast_routing_classifies_generic_native_and_mixed_without_execution(tmp_path):
    marker = tmp_path / "executed"
    generic = f'''Path({str(marker)!r}).touch()
class NXCModule:
    def on_login(self, context, connection):
        connection.execute("whoami")
        connection.upload_file("a", "b")
'''
    native = '''class NXCModule:
    def on_login(self, context, connection):
        connection.search("(cn=*)")
        connection.spider("share")
'''
    mixed = '''class NXCModule:
    def on_login(self, context, connection):
        connection.ps_execute("Get-Date")
        connection.query("SELECT 1")
'''

    generic_result = classify_nxc_module_source(generic)
    native_result = classify_nxc_module_source(native)
    mixed_result = classify_nxc_module_source(mixed)

    assert generic_result.route == "provider-compatible"
    assert generic_result.generic_hooks == ("execute", "upload_file")
    assert native_result.route == "native-protocol"
    assert native_result.native_operations == ("search", "spider")
    assert mixed_result.route == "mixed"
    assert mixed_result.generic_hooks == ("ps_execute",)
    assert mixed_result.native_operations == ("query",)
    assert not marker.exists()


def test_ast_routing_ignores_unrelated_object_methods():
    result = classify_nxc_module_source('''class NXCModule:
    def on_login(self, context, connection):
        helper.execute("local")
        context.log.info("message")
''')

    assert result.route == "native-protocol"
    assert result.generic_hooks == ()
    assert result.native_operations == ()


def test_routing_report_lists_modules_by_route(tmp_path):
    (tmp_path / "exec.py").write_text('''class NXCModule:
    name = "exec"
    description = "execute"
    supported_protocols = ["smb"]
    def on_login(self, context, connection):
        connection.execute("whoami")
''', encoding="utf-8")
    (tmp_path / "ldap.py").write_text('''class NXCModule:
    name = "ldap"
    description = "query"
    supported_protocols = ["ldap"]
    def on_login(self, context, connection):
        connection.search("(cn=*)")
''', encoding="utf-8")

    report = build_nxc_routing_report([tmp_path])

    assert report == {
        "exec": {
            "route": "provider-compatible",
            "generic_hooks": ["execute"],
            "native_operations": [],
            "path": str(tmp_path / "exec.py"),
        },
        "ldap": {
            "route": "native-protocol",
            "generic_hooks": [],
            "native_operations": ["search"],
            "path": str(tmp_path / "ldap.py"),
        },
    }
