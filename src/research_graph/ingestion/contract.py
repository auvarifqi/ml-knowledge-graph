from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class Edge(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    relation: str
    target: str


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    id: str
    type: str
    label: str
    properties: dict[str, Any]
    kind: str
    source: str
    verified: bool
    valid_from: str
    valid_until: str | None = None
    recorded_at: str
    superseded_at: str | None = None
    edges: list[Edge] = Field(default_factory=list)


class Ontology(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    version: str = Field(pattern=r"^[0-9]+\.[0-9]+\.[0-9]+$")
    entities: dict[str, dict[str, Literal["number", "string", "integer"]]]
    relationships: dict[str, list[str | int]]
