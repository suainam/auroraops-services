import json
import re
from pathlib import Path

import jinja2
import yaml
import pytest


ROOT = Path(__file__).resolve().parents[2]
TEMPLATE_ROOT = (
    ROOT
    / "collections/ansible_collections/vps/services/roles/docker_apps/templates"
)


def _regex_replace(value: str, pattern: str, replacement: str) -> str:
    return re.sub(pattern, replacement, value)


def test_client_capability_profile_renders_dns_contract_without_app_managed_tun():
    environment = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(TEMPLATE_ROOT)),
        undefined=jinja2.StrictUndefined,
    )
    environment.filters["regex_replace"] = _regex_replace
    environment.filters["to_json"] = json.dumps
    template = environment.get_template("sub_store_capability_profile.yaml.j2")
    rendered = template.render(
        docker_apps_sub_store_capability_providers=[],
        sub_store_capability_provider_display_groups={},
        sub_store_capability_fake_ip_range="198.19.0.0/16",
        singbox_domain="proxy.example.com",
        sub_store_capability_private_rules=[],
        sub_store_capability_private_fake_ip_filter=["+.corp.example.com"],
    )
    try:
        profile = yaml.safe_load(rendered)
    except yaml.scanner.ScannerError as exc:
        pytest.fail(f"PyYAML ScannerError encountered while parsing rendered template: {exc}")
    assert isinstance(profile, dict)
    assert "tun" not in profile
    assert profile["sniffer"] == {
        "enable": True,
        "parse-pure-ip": True,
        "override-destination": True,
        "sniff": {"TLS": {"ports": [443]}},
    }

    dns = profile["dns"]
    assert dns["ipv6"] is True
    assert dns["respect-rules"] is True
    assert dns["default-nameserver"] == ["223.5.5.5", "119.29.29.29"]
    assert dns["nameserver"] == [
        "https://1.1.1.1/dns-query",
        "https://8.8.8.8/dns-query",
    ]
    assert dns["proxy-server-nameserver"] == ["223.5.5.5", "119.29.29.29"]
    assert "fallback" not in dns
    assert "fallback-filter" not in dns
    assert "geosite:cn" in dns["fake-ip-filter"]
    assert "+.corp.example.com" in dns["fake-ip-filter"]
    assert "geosite:geolocation-!cn" in dns["nameserver-policy"]
    assert dns["nameserver-policy"]["geosite:geolocation-!cn"] == [
        "https://1.1.1.1/dns-query#🚀 默认代理",
        "https://8.8.8.8/dns-query#🚀 默认代理",
    ]
    assert dns["nameserver-policy"]["+.suai.eu.org"] == ["223.5.5.5", "119.29.29.29"]
    assert "geosite:cn,private" in dns["nameserver-policy"]
    assert dns["nameserver-policy"]["geosite:cn,private"] == [
        "223.5.5.5",
        "119.29.29.29",
    ]
    domestic_domains_key = next((k for k in dns["nameserver-policy"] if "+.argotunnel.com" in k), None)
    assert domestic_domains_key is not None
    assert "+.corp.example.com" in domestic_domains_key
    assert "proxy.example.com" in domestic_domains_key
    assert dns["nameserver-policy"][domestic_domains_key] == [
        "223.5.5.5",
        "119.29.29.29",
    ]



def test_mihomo_profile_wrapper_keeps_sniffer_and_tun_separate_under_ansible_trimming():
    """Included capability template must not concatenate into the tun block."""
    environment = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(TEMPLATE_ROOT)),
        undefined=jinja2.StrictUndefined,
        trim_blocks=True,
        keep_trailing_newline=False,
    )
    environment.filters["regex_replace"] = _regex_replace
    environment.filters["to_json"] = json.dumps
    rendered = environment.get_template("sub_store_mihomo_profile.yaml.j2").render(
        docker_apps_sub_store_capability_providers=[],
        sub_store_capability_provider_display_groups={},
        sub_store_capability_fake_ip_range="198.19.0.0/16",
        singbox_domain="proxy.example.com",
        sub_store_capability_private_rules=[],
        sub_store_capability_private_fake_ip_filter=["+.corp.example.com"],
    )
    profile = yaml.safe_load(rendered)
    assert profile["sniffer"]["sniff"]["TLS"]["ports"] == [443]
    assert profile["tun"]["enable"] is True
