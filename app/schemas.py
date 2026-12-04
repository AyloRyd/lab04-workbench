"""Контракти даних між агентами: кожен агент повертає JSON за схемою."""

from typing import Literal

from pydantic import BaseModel, Field


class Requirement(BaseModel):
    id: str = Field(
        description="Requirement ID in the Flanr SRS format FR-<AREA>-<NNN>, e.g. FR-LIST-012"
    )
    title: str = Field(description="Short title of the requirement")
    statement: str = Field(
        description="One sentence with exactly one RFC 2119 keyword: MUST, SHOULD or MAY"
    )
    priority: Literal["Must", "Should", "Could"] = Field(description="MoSCoW priority")
    release: Literal["MVP", "R2", "Later"] = Field(description="Planned release")
    rationale: str = Field(description="Why the requirement is needed")
    acceptance_criteria: list[str] = Field(
        description="3-6 Gherkin scenarios, each with Given, When and Then on one line"
    )
    related_rules: list[str] = Field(
        description="IDs of Flanr business rules the requirement depends on, e.g. BR-005"
    )
    assumptions: list[str] = Field(description="Assumptions and open questions")


class Conflict(BaseModel):
    rule_id: str = Field(description="ID of the business rule, e.g. BR-004")
    problem: str = Field(
        description="How the requirement contradicts or ignores the rule"
    )
    fix: str = Field(description="Concrete change to the requirement")


class ConsistencyReview(BaseModel):
    consistency: int = Field(
        ge=1, le=5, description="1 = contradicts the rules, 5 = fully consistent"
    )
    conflicts: list[Conflict] = Field(
        description="Conflicts with Flanr business rules; empty if none"
    )


class TestReview(BaseModel):
    testability: int = Field(
        ge=1, le=5, description="1 = untestable, 5 = fully testable"
    )
    missing_cases: list[str] = Field(
        description="Important cases the criteria do not cover"
    )
    test_cases: list[str] = Field(
        description="Concrete test cases with input and expected result"
    )


class Verdict(BaseModel):
    decision: Literal["APPROVE", "REVISE"]
    comments: list[str] = Field(description="Specific changes the analyst must make")
