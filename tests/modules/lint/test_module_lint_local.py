import shutil
from pathlib import Path

import pytest

import nf_core.modules.lint
from nf_core.components.lint import LintExceptionError

from ...test_modules import TestModules


class TestModulesLintLocal(TestModules):
    """Test ModuleLint functionality with local modules"""

    def setUp(self):
        """Set up test fixtures by installing required modules"""
        super().setUp()
        # Install trimgalore module for all tests in this class
        if not self.mods_install.install("trimgalore"):
            self.skipTest("Could not install trimgalore module")

    def test_modules_lint_local(self):
        """Test linting local modules"""
        installed = Path(self.pipeline_dir, "modules", "nf-core", "trimgalore")
        local = Path(self.pipeline_dir, "modules", "local", "trimgalore")
        shutil.move(installed, local)
        module_lint = nf_core.modules.lint.ModuleLint(directory=self.pipeline_dir)
        module_lint.lint(print_results=False, local=True)
        assert len(module_lint.failed) == 0, f"Linting failed with {[x.__dict__ for x in module_lint.failed]}"
        assert len(module_lint.passed) > 0
        assert len(module_lint.warned) >= 0

    def test_modules_lint_local_tool_subtool(self):
        """Test that a local module in a TOOL/SUBTOOL directory keeps its full name"""
        installed = Path(self.pipeline_dir, "modules", "nf-core", "trimgalore")
        local = Path(self.pipeline_dir, "modules", "local", "trimgalore", "sub")
        local.parent.mkdir(parents=True)
        shutil.move(installed, local)
        main_nf = local / "main.nf"
        main_nf.write_text(main_nf.read_text().replace("process TRIMGALORE", "process TRIMGALORE_SUB"))
        module_lint = nf_core.modules.lint.ModuleLint(directory=self.pipeline_dir)
        assert [m.component_name for m in module_lint.all_local_components] == ["trimgalore/sub"]
        module_lint.lint(print_results=False, local=True)
        assert len(module_lint.failed) == 0, f"Linting failed with {[x.__dict__ for x in module_lint.failed]}"
        passed = [x.lint_test for x in module_lint.passed if x.component_name == "trimgalore/sub"]
        assert "module_process_name" in passed

    def test_modules_lint_local_missing_files(self):
        """Test linting local modules with missing files"""
        installed = Path(self.pipeline_dir, "modules", "nf-core", "trimgalore")
        local = Path(self.pipeline_dir, "modules", "local", "trimgalore")
        shutil.move(installed, local)
        Path(self.pipeline_dir, "modules", "local", "trimgalore", "environment.yml").unlink()
        Path(self.pipeline_dir, "modules", "local", "trimgalore", "meta.yml").unlink()
        module_lint = nf_core.modules.lint.ModuleLint(directory=self.pipeline_dir)
        module_lint.lint(print_results=False, local=True)
        assert len(module_lint.failed) == 0, f"Linting failed with {[x.__dict__ for x in module_lint.failed]}"
        assert len(module_lint.passed) > 0
        assert len(module_lint.warned) >= 0
        warnings = [x.message for x in module_lint.warned]
        assert "Module's `environment.yml` does not exist" in warnings
        assert "Module `meta.yml` does not exist" in warnings

    def test_modules_lint_local_old_format(self):
        """Test linting local modules in old format"""
        Path(self.pipeline_dir, "modules", "local").mkdir()
        installed = Path(self.pipeline_dir, "modules", "nf-core", "trimgalore", "main.nf")
        local = Path(self.pipeline_dir, "modules", "local", "trimgalore.nf")
        shutil.move(installed, local)
        self.mods_remove.remove("trimgalore", force=True)
        module_lint = nf_core.modules.lint.ModuleLint(directory=self.pipeline_dir)
        module_lint.lint(print_results=False, local=True)
        assert len(module_lint.failed) == 0, f"Linting failed with {[x.__dict__ for x in module_lint.failed]}"
        assert len(module_lint.passed) > 0
        assert len(module_lint.warned) >= 0

    def test_modules_lint_local_named(self):
        """Test linting a specific named local module"""
        installed = Path(self.pipeline_dir, "modules", "nf-core", "trimgalore")
        local = Path(self.pipeline_dir, "modules", "local", "trimgalore")
        shutil.move(installed, local)
        self.mods_remove.remove("trimgalore", force=True)
        other_local = Path(self.pipeline_dir, "modules", "local", "other_module")
        other_local.mkdir(parents=True)
        (other_local / "main.nf").write_text("// TODO nf-core: placeholder\nprocess OTHER_MODULE {}\n")

        module_lint = nf_core.modules.lint.ModuleLint(directory=self.pipeline_dir)
        module_lint.lint(module="trimgalore", print_results=False, local=True)
        assert len(module_lint.failed) == 0, f"Linting failed with {[x.__dict__ for x in module_lint.failed]}"
        assert len(module_lint.passed) > 0
        linted_names = {r.component_name for r in (*module_lint.passed, *module_lint.warned)}
        assert linted_names == {"trimgalore"}

    def test_modules_lint_local_named_same_name_as_remote(self):
        """Test linting a named local module when a remote module with the same name exists"""
        installed = Path(self.pipeline_dir, "modules", "nf-core", "trimgalore")
        local = Path(self.pipeline_dir, "modules", "local", "trimgalore")
        shutil.copytree(installed, local)
        (local / "meta.yml").unlink()

        module_lint = nf_core.modules.lint.ModuleLint(directory=self.pipeline_dir)
        module_lint.lint(module="trimgalore", print_results=False, local=True)
        assert len(module_lint.failed) == 0
        assert len(module_lint.passed) > 0
        warnings = [x.message for x in module_lint.warned]
        assert "Module `meta.yml` does not exist" in warnings

    def test_modules_lint_local_named_tool_subtool_and_old_format(self):
        """Test named local module linting for TOOL/SUBTOOL folders and legacy .nf files"""
        installed = Path(self.pipeline_dir, "modules", "nf-core", "trimgalore")
        local_sub = Path(self.pipeline_dir, "modules", "local", "trimgalore", "sub")
        local_sub.parent.mkdir(parents=True)
        shutil.move(installed, local_sub)
        main_nf = local_sub / "main.nf"
        main_nf.write_text(main_nf.read_text().replace("process TRIMGALORE", "process TRIMGALORE_SUB"))

        legacy = Path(self.pipeline_dir, "modules", "local", "legacy_mod.nf")
        shutil.copy(main_nf, legacy)
        legacy.write_text(legacy.read_text().replace("process TRIMGALORE_SUB", "process LEGACY_MOD"))

        module_lint = nf_core.modules.lint.ModuleLint(directory=self.pipeline_dir)
        module_lint.lint(module="trimgalore", print_results=False, local=True)
        assert len(module_lint.failed) == 0
        assert {r.component_name for r in module_lint.passed} == {"trimgalore/sub"}

        legacy_lint = nf_core.modules.lint.ModuleLint(directory=self.pipeline_dir)
        legacy_lint.lint(module="legacy_mod", print_results=False, local=True)
        assert len(legacy_lint.failed) == 0
        assert len(legacy_lint.passed) > 0
        assert {r.component_name for r in legacy_lint.passed} == {"legacy_mod.nf"}

    def test_modules_lint_local_named_not_found(self):
        """Test linting a nonexistent named local module raises LintExceptionError"""
        module_lint = nf_core.modules.lint.ModuleLint(directory=self.pipeline_dir)
        with pytest.raises(LintExceptionError, match="Could not find the specified module: 'nonexistent'"):
            module_lint.lint(module="nonexistent", print_results=False, local=True)
