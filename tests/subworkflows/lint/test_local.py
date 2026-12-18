import shutil
from pathlib import Path

import pytest

import nf_core.subworkflows
from nf_core.components.lint import LintExceptionError

from ...test_subworkflows import TestSubworkflows


class TestSubworkflowsLintLocal(TestSubworkflows):
    """Test linting local subworkflows"""

    def setUp(self) -> None:
        super().setUp()
        assert self.subworkflow_install.install("fastq_align_bowtie2")
        self.install_path = Path(self.pipeline_dir, "subworkflows", "nf-core", "fastq_align_bowtie2")
        self.local_path = Path(self.pipeline_dir, "subworkflows", "local", "fastq_align_bowtie2")

    def test_subworkflows_lint_local(self):
        shutil.move(self.install_path, self.local_path)
        subworkflow_lint = nf_core.subworkflows.SubworkflowLint(directory=self.pipeline_dir)
        subworkflow_lint.lint(print_results=False, local=True)
        assert len(subworkflow_lint.failed) == 0, f"Linting failed with {[x.__dict__ for x in subworkflow_lint.failed]}"
        assert len(subworkflow_lint.passed) > 0
        assert len(subworkflow_lint.warned) >= 0

    def test_subworkflows_lint_local_missing_files(self):
        shutil.move(self.install_path, self.local_path)
        Path(self.local_path, "meta.yml").unlink()
        subworkflow_lint = nf_core.subworkflows.SubworkflowLint(directory=self.pipeline_dir)
        subworkflow_lint.lint(print_results=False, local=True)
        assert len(subworkflow_lint.failed) == 0, f"Linting failed with {[x.__dict__ for x in subworkflow_lint.failed]}"
        assert len(subworkflow_lint.passed) > 0
        assert len(subworkflow_lint.warned) >= 0
        warnings = [x.message for x in subworkflow_lint.warned]
        assert "Subworkflow `meta.yml` does not exist" in warnings

    def test_subworkflows_lint_local_old_format(self):
        Path(self.pipeline_dir, "subworkflows", "local").mkdir(exist_ok=True)
        local = Path(self.pipeline_dir, "subworkflows", "local", "fastq_align_bowtie2.nf")
        shutil.copy(Path(self.install_path, "main.nf"), local)
        self.subworkflow_remove.remove("fastq_align_bowtie2", force=True)
        subworkflow_lint = nf_core.subworkflows.SubworkflowLint(directory=self.pipeline_dir)
        subworkflow_lint.lint(print_results=False, local=True)
        assert len(subworkflow_lint.failed) == 0, f"Linting failed with {[x.__dict__ for x in subworkflow_lint.failed]}"
        assert len(subworkflow_lint.passed) > 0
        assert len(subworkflow_lint.warned) >= 0

    def test_subworkflows_lint_local_named(self):
        """Test linting a specific named local subworkflow (even when another local subworkflow exists)"""
        shutil.move(self.install_path, self.local_path)
        self.subworkflow_remove.remove("fastq_align_bowtie2", force=True)
        other_local = Path(self.pipeline_dir, "subworkflows", "local", "other_subworkflow")
        other_local.mkdir(parents=True)
        (other_local / "main.nf").write_text("// TODO nf-core: placeholder\nworkflow OTHER_SUBWORKFLOW {}\n")

        subworkflow_lint = nf_core.subworkflows.SubworkflowLint(directory=self.pipeline_dir)
        subworkflow_lint.lint(subworkflow="fastq_align_bowtie2", print_results=False, local=True)
        assert len(subworkflow_lint.failed) == 0, f"Linting failed with {[x.__dict__ for x in subworkflow_lint.failed]}"
        assert len(subworkflow_lint.passed) > 0
        linted_names = {r.component_name for r in (*subworkflow_lint.passed, *subworkflow_lint.warned)}
        assert linted_names == {"fastq_align_bowtie2"}

    def test_subworkflows_lint_local_named_same_name_as_remote(self):
        """Test linting a named local subworkflow when a remote subworkflow with the same name exists"""
        shutil.copytree(self.install_path, self.local_path)
        Path(self.local_path, "meta.yml").unlink()

        subworkflow_lint = nf_core.subworkflows.SubworkflowLint(directory=self.pipeline_dir)
        subworkflow_lint.lint(subworkflow="fastq_align_bowtie2", print_results=False, local=True)
        assert len(subworkflow_lint.failed) == 0
        assert len(subworkflow_lint.passed) > 0
        warnings = [x.message for x in subworkflow_lint.warned]
        assert "Subworkflow `meta.yml` does not exist" in warnings

    def test_subworkflows_lint_local_named_old_format(self):
        """Test linting a named legacy single-file local subworkflow without the .nf suffix"""
        Path(self.pipeline_dir, "subworkflows", "local").mkdir(exist_ok=True)
        local = Path(self.pipeline_dir, "subworkflows", "local", "fastq_align_bowtie2.nf")
        shutil.copy(Path(self.install_path, "main.nf"), local)
        self.subworkflow_remove.remove("fastq_align_bowtie2", force=True)

        subworkflow_lint = nf_core.subworkflows.SubworkflowLint(directory=self.pipeline_dir)
        subworkflow_lint.lint(subworkflow="fastq_align_bowtie2", print_results=False, local=True)
        assert len(subworkflow_lint.failed) == 0, f"Linting failed with {[x.__dict__ for x in subworkflow_lint.failed]}"
        assert len(subworkflow_lint.passed) > 0
        assert {r.component_name for r in subworkflow_lint.passed} == {"fastq_align_bowtie2.nf"}

    def test_subworkflows_lint_local_named_not_found(self):
        """Test linting a nonexistent named local subworkflow raises LintExceptionError"""
        subworkflow_lint = nf_core.subworkflows.SubworkflowLint(directory=self.pipeline_dir)
        with pytest.raises(LintExceptionError, match="Could not find the specified subworkflow: 'nonexistent'"):
            subworkflow_lint.lint(subworkflow="nonexistent", print_results=False, local=True)
