"""Copy profiles/*.yaml into the built package so wheel installs can load them."""

from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py


class BuildWithProfiles(build_py):
    def run(self):
        super().run()
        if getattr(self, "editable_mode", False):
            return
        target = Path(self.build_lib) / "open_ectd_validator" / "data" / "profiles"
        self.mkpath(str(target))
        for source in sorted((Path(__file__).parent / "profiles").glob("*.yaml")):
            self.copy_file(str(source), str(target / source.name))


setup(cmdclass={"build_py": BuildWithProfiles})
