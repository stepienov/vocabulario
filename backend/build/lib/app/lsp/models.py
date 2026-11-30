"""Modele Pydantic dla manifestów LSP."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

GridKey = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]*$")]
GridLabel = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class GridModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class GridDimension(GridModel):
    label: GridLabel
    values: dict[GridKey, GridLabel] = Field(min_length=1)


class GridCondition(GridModel):
    feature: GridKey
    one_of: list[GridKey] = Field(min_length=1)

    @model_validator(mode="after")
    def unique_values(self) -> GridCondition:
        if len(set(self.one_of)) != len(self.one_of):
            raise ValueError(f"duplicate values in condition for {self.feature}")
        return self


class GridSlot(GridModel):
    key: GridKey
    label: GridLabel
    axes: dict[GridKey, GridKey] = Field(default_factory=dict)
    kind: Literal["synthetic", "construction"]
    when: list[GridCondition] = Field(default_factory=list)


class InflectionCategory(GridModel):
    state: Literal["grid", "conditional", "invariant"]
    axes: dict[GridKey, GridDimension] = Field(default_factory=dict)
    features: dict[GridKey, GridDimension] = Field(default_factory=dict)
    slots: list[GridSlot] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_grid(self) -> InflectionCategory:
        if self.state == "invariant":
            if self.axes or self.features or self.slots:
                raise ValueError("invariant category cannot contain axes, features or slots")
            return self
        if not self.slots:
            raise ValueError(f"{self.state} category requires slots")
        if self.state == "conditional" and not any(slot.when for slot in self.slots):
            raise ValueError("conditional category requires a conditioned slot")
        keys: set[str] = set()
        for slot in self.slots:
            if slot.key in keys:
                raise ValueError(f"duplicate slot key {slot.key}")
            keys.add(slot.key)
            for axis, value in slot.axes.items():
                if axis not in self.axes or value not in self.axes[axis].values:
                    raise ValueError(f"slot {slot.key}: unknown axis or value {axis}={value}")
            conditions: set[str] = set()
            for condition in slot.when:
                if condition.feature in conditions:
                    raise ValueError(f"slot {slot.key}: duplicate condition {condition.feature}")
                conditions.add(condition.feature)
                feature = self.features.get(condition.feature)
                if feature is None or any(value not in feature.values for value in condition.one_of):
                    raise ValueError(f"slot {slot.key}: unknown feature or value {condition.feature}")
        return self

    def slot_applicability(
        self, slot: GridSlot, feature_values: Mapping[str, str]
    ) -> bool | None:
        """Return true/false, or None when available word features cannot decide."""
        if self.state == "invariant":
            return False
        if slot not in self.slots:
            raise ValueError(f"slot {slot.key} does not belong to this category")
        unknown = False
        for condition in slot.when:
            feature = self.features[condition.feature]
            value = feature_values.get(condition.feature)
            if value not in feature.values:
                unknown = True
            elif value not in condition.one_of:
                return False
        return None if unknown else True


class InflectionGrids(GridModel):
    version: Literal[1]
    categories: dict[Literal["verb", "noun", "adj", "adv", "pron", "det", "num"], InflectionCategory]

    @model_validator(mode="after")
    def all_categories(self) -> InflectionGrids:
        required = {"verb", "noun", "adj", "adv", "pron", "det", "num"}
        missing = required - self.categories.keys()
        if missing:
            raise ValueError(f"missing inflection categories: {', '.join(sorted(missing))}")
        return self


class TenseItem(BaseModel):
    key: str
    label_l2: str
    person_grid: str | None = None


class PersonGrid(BaseModel):
    keys: list[str]
    labels: dict[str, str] = Field(default_factory=dict)


class VerbSpec(BaseModel):
    tenses: list[TenseItem] = Field(default_factory=list)
    non_finite: list[TenseItem] = Field(default_factory=list)
    person_grids: dict[str, PersonGrid] = Field(default_factory=dict)
    paradigm_rules: str = ""


class NounSpec(BaseModel):
    cases: list[str] = Field(default_factory=list)
    numbers: list[str] = Field(default_factory=list)
    genders: list[str] = Field(default_factory=list)


class AdjectiveSpec(BaseModel):
    full_declension: bool = False


class CardSection(BaseModel):
    key: str
    label_l2: str
    default_visible: bool = True


class LanguageManifest(BaseModel):
    code: str
    lsp_version: str
    name_en: str
    script: str = "Latn"
    rtl: bool = False
    inflection_kind: str = "person_tense"
    default_selected_tenses: list[str] = Field(default_factory=list)
    verbs: VerbSpec | None = None
    nouns: NounSpec | None = None
    adjectives: AdjectiveSpec | None = None
    inflection_grids: InflectionGrids | None = None
    ui_labels: dict[str, dict[str, str]] = Field(default_factory=dict)
    card_sections: list[CardSection] = Field(default_factory=list)

    def tense_keys(self) -> list[str]:
        if not self.verbs:
            return []
        return [t.key for t in self.verbs.tenses]

    def non_finite_keys(self) -> list[str]:
        if not self.verbs:
            return []
        return [t.key for t in self.verbs.non_finite]

    def label_for_tense(self, tense_key: str, *, app_lang: str) -> str:
        ui = self.ui_labels.get(app_lang, {})
        if tense_key in ui:
            return ui[tense_key]
        for t in (self.verbs.tenses if self.verbs else []):
            if t.key == tense_key:
                return t.label_l2
        for t in (self.verbs.non_finite if self.verbs else []):
            if t.key == tense_key:
                return t.label_l2
        return tense_key.replace("_", " ")

    def as_language_pack_dict(self) -> dict:
        """Kształt zgodny z legacy GET /language-packs/{code}."""
        verbs = self.verbs
        tenses = verbs.tenses if verbs else []
        non_finite = verbs.non_finite if verbs else []
        return {
            "code": self.code,
            "name_en": self.name_en,
            "script": self.script,
            "rtl": self.rtl,
            "show_conjugation_default": bool(tenses),
            "conjugation_kind": self.inflection_kind,
            "tenses": [{"key": t.key, "label": t.label_l2} for t in tenses],
            "non_finite": [{"key": t.key, "label": t.label_l2} for t in non_finite],
            "default_selected_tenses": list(self.default_selected_tenses),
            "lsp_version": self.lsp_version,
        }
