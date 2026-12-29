#!/usr/bin/env python3
"""Unit tests for update-downloads.py macOS architecture picking."""

import importlib.util
import unittest
from pathlib import Path

_SCRIPT = Path(__file__).resolve().parent / "update-downloads.py"
_spec = importlib.util.spec_from_file_location("update_downloads", _SCRIPT)
ud = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(ud)


def _asset(name: str) -> dict:
    return {
        "name": name,
        "browser_download_url": f"https://example.test/{name}",
    }


B5_ASSETS = [
    _asset("activitywatch-tauri-v0.14.0b5-macos-arm64.dmg"),
    _asset("activitywatch-tauri-v0.14.0b5-macos-arm64.zip"),
    _asset("activitywatch-tauri-v0.14.0b5-macos-x86_64.dmg"),
    _asset("activitywatch-tauri-v0.14.0b5-macos-x86_64.zip"),
    _asset("activitywatch-v0.14.0b5-macos-arm64.dmg"),
    _asset("activitywatch-v0.14.0b5-macos-arm64.zip"),
    _asset("activitywatch-v0.14.0b5-macos-x86_64.dmg"),
    _asset("activitywatch-v0.14.0b5-macos-x86_64.zip"),
    _asset("activitywatch-v0.14.0b5-windows-x86_64-setup.exe"),
    _asset("activitywatch-v0.14.0b5-windows-x86_64.zip"),
    _asset("activitywatch-v0.14.0b5-linux-x86_64.zip"),
    _asset("activitywatch-linux-x86_64.AppImage"),
    _asset("activitywatch-v0.14.0b5-linux-x86_64.deb"),
]

STABLE_INTEL_ONLY = [
    _asset("activitywatch-v0.13.2-macos-x86_64.dmg"),
    _asset("activitywatch-v0.13.2-macos-x86_64.zip"),
    _asset("activitywatch-v0.13.2-windows-x86_64-setup.exe"),
    _asset("activitywatch-v0.13.2-windows-x86_64.zip"),
    _asset("activitywatch-v0.13.2-linux-x86_64.zip"),
]


class PickPerArchTests(unittest.TestCase):
    def test_b5_lists_both_macos_arches_and_prefers_non_tauri(self):
        dmgs = ud._pick_per_arch(B5_ASSETS, r"macos.*\.dmg$")
        names = [a["name"] for a in dmgs]
        self.assertEqual(
            names,
            [
                "activitywatch-v0.14.0b5-macos-arm64.dmg",
                "activitywatch-v0.14.0b5-macos-x86_64.dmg",
            ],
        )

    def test_single_arch_release_still_lists_the_one_dmg(self):
        dmgs = ud._pick_per_arch(STABLE_INTEL_ONLY, r"macos.*\.dmg$")
        self.assertEqual(
            [a["name"] for a in dmgs],
            ["activitywatch-v0.13.2-macos-x86_64.dmg"],
        )

    def test_legacy_pick_drops_intel_on_dual_arch_release(self):
        # Guard the bug: a single _pick on macos*.dmg kept only arm64 because
        # that filename is shorter than the x86_64 sibling.
        picked = ud._pick(B5_ASSETS, r"macos.*\.dmg$")
        self.assertEqual(picked["name"], "activitywatch-v0.14.0b5-macos-arm64.dmg")

    def test_platforms_for_b5_exposes_intel_and_apple_silicon(self):
        platforms = ud.platforms_for(
            {"tag_name": "v0.14.0b5", "assets": B5_ASSETS},
            include_packages=False,
        )
        macos = next(p for p in platforms if p["name"] == "macOS")
        descs = [a.get("description", "") for a in macos["assets"]]
        self.assertTrue(any("Apple Silicon" in d for d in descs))
        self.assertTrue(any("Intel" in d for d in descs))
        titles = [a["title"] for a in macos["assets"]]
        self.assertEqual(titles.count(".dmg"), 2)
        self.assertEqual(titles.count(".zip"), 2)

    def test_platforms_for_stable_intel_only_unchanged(self):
        platforms = ud.platforms_for(
            {"tag_name": "v0.13.2", "assets": STABLE_INTEL_ONLY},
            include_packages=False,
        )
        macos = next(p for p in platforms if p["name"] == "macOS")
        self.assertEqual(
            [a["title"] + a.get("description", "") for a in macos["assets"]],
            [".dmg (recommended) (Intel)", ".zip (Intel)"],
        )

    def test_stable_block_lists_android_without_beta_label(self):
        block = ud.build_block(
            {"tag_name": "v0.13.2", "assets": STABLE_INTEL_ONLY},
            include_packages=True,
            with_android=True,
        )
        android = next(p for p in block["platforms"] if p["name"] == "Android")
        self.assertEqual(android["assets"], ud.ANDROID["assets"])
        self.assertEqual(
            [a["title"] for a in android["assets"]], ["Play Store", "F-Droid"]
        )
        for asset in android["assets"]:
            self.assertNotIn("description", asset)


class LinuxArchitectureTests(unittest.TestCase):
    def test_linux_downloads_label_architecture_without_changing_urls(self):
        platforms = ud.platforms_for(
            {"tag_name": "v0.14.0b5", "assets": B5_ASSETS},
            include_packages=True,
        )
        linux = next(p for p in platforms if p["name"] == "Linux")
        self.assertEqual(
            [(a["title"], a.get("description", "")) for a in linux["assets"][:3]],
            [(".zip", " (x86_64)"), (".AppImage", " (x86_64)"),
             (".deb", " (x86_64)")],
        )
        self.assertEqual(
            [a["url"] for a in linux["assets"][:3]],
            [a["browser_download_url"] for a in B5_ASSETS[-3:]],
        )
        self.assertEqual(linux["assets"][3:], ud.PACKAGE_LINKS["Linux"])

    def test_arm64_label_is_not_apple_silicon_on_linux(self):
        for arch in ("arm64", "aarch64"):
            with self.subTest(arch=arch):
                platforms = ud.platforms_for(
                    {"assets": [_asset(f"activitywatch-linux-{arch}.AppImage")]},
                    include_packages=False,
                )
                linux = next(p for p in platforms if p["name"] == "Linux")
                self.assertEqual(linux["assets"][0]["description"], " (ARM64)")

    def test_v0145_lists_the_arm64_tauri_builds_after_x86_64(self):
        names = [
        "activitywatch-linux-x86_64-manylinux_2_28.AppImage",
        "activitywatch-linux-x86_64.AppImage",
        "activitywatch-tauri-0.14.5-linux-aarch64-deb.deb",
        "activitywatch-tauri-0.14.5-linux-aarch64-rpm.rpm",
        "activitywatch-tauri-0.14.5-linux-aarch64.AppImage",
        "activitywatch-tauri-0.14.5-linux-x86_64-deb.deb",
        "activitywatch-tauri-0.14.5-linux-x86_64-rpm.rpm",
        "activitywatch-tauri-0.14.5-linux-x86_64.AppImage",
        "activitywatch-tauri-v0.14.5-linux-aarch64.AppImage",
        "activitywatch-tauri-v0.14.5-linux-aarch64.deb",
        "activitywatch-tauri-v0.14.5-linux-aarch64.rpm",
        "activitywatch-tauri-v0.14.5-linux-aarch64.zip",
        "activitywatch-tauri-v0.14.5-linux-x86_64.AppImage",
        "activitywatch-tauri-v0.14.5-linux-x86_64.deb",
        "activitywatch-tauri-v0.14.5-linux-x86_64.rpm",
        "activitywatch-tauri-v0.14.5-linux-x86_64.zip",
        "activitywatch-v0.14.5-linux-x86_64-manylinux_2_28.zip",
        "activitywatch-v0.14.5-linux-x86_64.deb",
        "activitywatch-v0.14.5-linux-x86_64.zip",
        ]
        platforms = ud.platforms_for(
            {"tag_name": "v0.14.5", "assets": [_asset(n) for n in names]},
            include_packages=False,
        )
        linux = next(p for p in platforms if p["name"] == "Linux")
        self.assertEqual(
            [(a["title"], a.get("description", "")) for a in linux["assets"]],
            [(".zip", " (x86_64)"), (".AppImage", " (x86_64)"), (".deb", " (x86_64)"),
             (".zip", ud._LINUX_ARM_TAURI), (".AppImage", ud._LINUX_ARM_TAURI),
             (".deb", ud._LINUX_ARM_TAURI), (".rpm", ud._LINUX_ARM_TAURI)],
        )
        arm_urls = [a["url"] for a in linux["assets"][3:]]
        self.assertTrue(all("tauri-v0.14.5-linux-aarch64." in u for u in arm_urls))
        self.assertEqual(len(set(a["url"] for a in linux["assets"])), 7)

    def test_arm64_tauri_label_without_classic_packages(self):
        names = [
            "activitywatch-tauri-v0.14.5-linux-aarch64.AppImage",
            "activitywatch-tauri-v0.14.5-linux-aarch64.deb",
            "activitywatch-tauri-v0.14.5-linux-aarch64.rpm",
            "activitywatch-tauri-v0.14.5-linux-aarch64.zip",
        ]
        for include_packages in (False, True):
            with self.subTest(include_packages=include_packages):
                block = ud.build_block(
                    {"tag_name": "v0.14.5", "assets": [_asset(n) for n in names]},
                    include_packages=include_packages,
                    with_android=include_packages,
                )
                linux = next(p for p in block["platforms"] if p["name"] == "Linux")
                downloads = linux["assets"][:4]
                self.assertEqual(len(downloads), 4)
                self.assertEqual(
                    {a["url"] for a in downloads},
                    {_asset(n)["browser_download_url"] for n in names},
                )
                self.assertEqual(
                    [a.get("description", "") for a in downloads],
                    [" (ARM64, Tauri version)"] * 4,
                )
                self.assertEqual(
                    linux["assets"][4:],
                    ud.PACKAGE_LINKS["Linux"] if include_packages else [],
                )

    def test_unknown_architecture_is_not_guessed(self):
        platforms = ud.platforms_for(
            {"assets": [_asset("activitywatch-linux.AppImage")]},
            include_packages=False,
        )
        linux = next(p for p in platforms if p["name"] == "Linux")
        self.assertNotIn("description", linux["assets"][0])


if __name__ == "__main__":
    unittest.main()
