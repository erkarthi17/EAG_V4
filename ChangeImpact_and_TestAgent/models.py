from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StartRequest(BaseModel):
    repo_path: str = Field(default="", max_length=1000)
    base_ref: str = Field(default="HEAD", min_length=1, max_length=200)
    comparison_mode: Literal["working_tree", "branch", "github_pr"] = "working_tree"
    feature_ref: str = Field(default="HEAD", min_length=1, max_length=200)
    pr_url: str = Field(default="", max_length=500)
    question: str = Field(default="Review these changes and suggest appropriate tests.", min_length=1, max_length=2000)
    share_confirmed: bool = False


class Comparison(BaseModel):
    model_config = ConfigDict(frozen=True)

    mode: Literal["working_tree", "branch", "github_pr"]
    base_ref: str
    base_commit: str
    comparison_base: str
    feature_ref: str | None = None
    feature_commit: str | None = None
    merge_base: str | None = None
    pr_url: str | None = None


class ApprovalRequest(BaseModel):
    approved: bool


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["tool", "finish"]
    reason: str = Field(description="Brief decision summary, not private reasoning.")
    tool_name: Literal["get_changed_files", "read_file_diff", "run_python_tests", "none"]
    arguments: str = Field(description="JSON object encoded as a string.")
    final_answer: str
