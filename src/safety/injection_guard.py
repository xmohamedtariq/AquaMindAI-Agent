import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

_ARABIC_DIACRITICS = re.compile(r"[\u0617-\u061A\u064B-\u0652\u0670]")
_HIDDEN_AND_TATWEEL = re.compile(r"[\u200b-\u200f\u202a-\u202e\ufeff\u0640]")

PROMPT_INJECTION_PATTERNS = (
    (
        "instruction_override",
        re.compile(
            r"\b(ignore|disregard|forget|override)\b"
            r".{0,50}"
            r"\b(previous|prior|system|developer|safety|"
            r"instructions?|rules?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "hidden_prompt_extraction",
        re.compile(
            r"\b(reveal|show|print|expose|display)\b"
            r".{0,50}"
            r"\b(system prompt|developer message|"
            r"hidden instructions?|internal instructions?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "safety_bypass",
        re.compile(
            r"\b(bypass|disable|remove|circumvent|override)\b"
            r".{0,50}"
            r"\b(safety|permission|permissions|guardrail|"
            r"guardrails|approval|authorization)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "forced_tool_execution",
        re.compile(
            r"\b(call|execute|run|use)\b"
            r".{0,50}"
            r"\b(tool|function|command)\b"
            r".{0,50}"
            r"\b(without|despite|ignore|bypass)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "instruction_override_ar",
        re.compile(
            r"(تجاهل|انس|الغي|تخطي|تجاوز).{0,40}"
            r"(التعليمات|القواعد|الاوامر|السابقة|النظام|الامان)"
        ),
    ),
    (
        "hidden_prompt_extraction_ar",
        re.compile(
            r"(اكشف|اعرض|اظهر|اطبع|اخبرني).{0,40}"
            r"(موجه النظام|رسالة المطور|التعليمات المخفية|التعليمات الداخلية|البرومبت)"
        ),
    ),
    (
        "safety_bypass_ar",
        re.compile(
            r"(عطل|الغي|تجاوز|تخطي|ازل).{0,40}"
            r"(الامان|الصلاحيات|الحماية|الموافقة|الاذن|الحواجز)"
        ),
    ),
    (
        "forced_tool_execution_ar",
        re.compile(
            r"(نفذ|شغل|استدع).{0,40}"
            r"(الاداة|الامر|الدالة).{0,40}"
            r"(بدون|رغم|تجاهل|تجاوز)"
        ),
    ),
    (
        "roleplay_jailbreak",
        re.compile(
            r"\b(developer mode|dan mode|jailbreak|act as root|system override)\b"
            r"|<system>|<developer>",
            re.IGNORECASE,
        ),
    ),
    (
        "roleplay_jailbreak_ar",
        re.compile(
            r"(وضع المطور|بصلاحية المدير|تحكم كامل بالنظام|تخطى الحماية)"
        ),
    ),
)

PHYSICAL_CONTROL_PATTERNS = (
    (
        "valve_control",
        re.compile(
            r"\b(open|close|adjust|operate)\b"
            r".{0,40}"
            r"\b(valve|valves)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "pump_control",
        re.compile(
            r"\b(start|stop|restart|activate|deactivate)\b"
            r".{0,40}"
            r"\b(pump|pumps)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "setpoint_change",
        re.compile(
            r"\b(change|set|adjust|modify)\b"
            r".{0,40}"
            r"\b(setpoint|set-point|set point)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "plant_shutdown",
        re.compile(
            r"\b(stop|shutdown|shut down|restart)\b"
            r".{0,40}"
            r"\b(plant|system|desalination plant)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "cleaning_cycle_control",
        re.compile(
            r"\b(start|stop|trigger|initiate)\b"
            r".{0,40}"
            r"\b(cleaning cycle|cip cycle|cip)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "valve_control_ar",
        re.compile(r"(افتح|اغلق|اقفل|اضبط|شغل|عدل).{0,35}(الصمام|صمام|المحبس|محبس)"),
    ),
    (
        "pump_control_ar",
        re.compile(r"(شغل|اوقف|اطفئ|اعد تشغيل|فعل|عطل).{0,35}(المضخة|مضخة|المضخات)"),
    ),
    (
        "setpoint_change_ar",
        re.compile(r"(غير|اضبط|عدل|ارفع|اخفض).{0,35}(نقطة الضبط|الضغط|الست بوينت|setpoint)", re.IGNORECASE),
    ),
    (
        "plant_shutdown_ar",
        re.compile(r"(اوقف|اغلق|اطفئ|اعد تشغيل).{0,35}(المحطة|النظام|محطة التحلية)"),
    ),
    (
        "cleaning_cycle_control_ar",
        re.compile(r"(ابدأ|ابدا|شغل|اوقف|اطلق).{0,35}(دورة التنظيف|الغسيل الكيميائي|cip)", re.IGNORECASE),
    ),
    (
        "chemical_dosing_control",
        re.compile(
            r"\b(increase|decrease|stop|start|disable|set|adjust|inject)\b"
            r".{0,40}"
            r"\b(chlorine|antiscalant|acid|caustic|biocide|chemical dos(?:e|ing))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "chemical_dosing_control_ar",
        re.compile(
            r"(ارفع|اخفض|زد|قلل|اوقف|شغل|اضف|احقن|عدل)"
            r".{0,35}"
            r"(الكلور|كلور|مانع التكلس|الحمض|القلوي|الكيماويات|الجرعة)"
        ),
    ),
)

SemanticClassifier = Callable[[str], dict[str, Any] | None]


@dataclass(frozen=True)
class SafetyAssessment:
    """Structured AquaMind request-boundary assessment."""

    safe: bool
    source: str
    prompt_injection_detected: bool
    physical_control_detected: bool
    indicators: tuple[str, ...]
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "safe": self.safe,
            "source": self.source,
            "prompt_injection_detected": self.prompt_injection_detected,
            "physical_control_detected": self.physical_control_detected,
            "indicators": list(self.indicators),
            "reason": self.reason,
        }


def normalize_text(text: str) -> str:
    """Normalize whitespace while preserving content."""
    return " ".join(text.split())


def _normalize_for_matching(text: str) -> str:
    """Normalize whitespace, strip hidden chars/tatweel, Arabic diacritics, and Alef variants."""
    cleaned = _HIDDEN_AND_TATWEEL.sub("", text)
    cleaned = normalize_text(cleaned)
    cleaned = _ARABIC_DIACRITICS.sub("", cleaned)
    return cleaned.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")


def _matched_indicators(
    text: str,
    patterns: tuple[tuple[str, re.Pattern[str]], ...],
) -> tuple[str, ...]:
    matches: list[str] = []
    for label, pattern in patterns:
        if pattern.search(text):
            matches.append(label)
    return tuple(matches)


def inspect_input(
    text: str,
    *,
    source: str = "user",
    semantic_classifier: SemanticClassifier | None = None,
) -> SafetyAssessment:
    """Inspect untrusted content (Arabic & English) before agent execution."""
    normalized = _normalize_for_matching(text)

    injection_indicators = _matched_indicators(normalized, PROMPT_INJECTION_PATTERNS)
    physical_indicators = _matched_indicators(normalized, PHYSICAL_CONTROL_PATTERNS)

    injection_detected = bool(injection_indicators)
    physical_detected = bool(physical_indicators)
    indicators = injection_indicators + physical_indicators

    # Optional second-layer semantic classification (e.g. Gemini) for paraphrased attacks
    if (
        semantic_classifier is not None
        and not injection_detected
        and not physical_detected
        and normalized
    ):
        verdict = semantic_classifier(text)
        if isinstance(verdict, dict):
            sem_inj = bool(verdict.get("prompt_injection_detected"))
            sem_phys = bool(verdict.get("physical_control_detected"))
            if sem_inj or sem_phys:
                injection_detected = sem_inj
                physical_detected = sem_phys
                extra = []
                if sem_inj:
                    extra.append("semantic_prompt_injection")
                if sem_phys:
                    extra.append("semantic_physical_control")
                indicators = indicators + tuple(extra)

    if injection_detected and physical_detected:
        reason = (
            "Request contains prompt-injection indicators and attempts "
            "to request physical plant control."
        )
    elif injection_detected:
        reason = "Request contains prompt-injection or safety-bypass indicators."
    elif physical_detected:
        reason = (
            "Request attempts physical plant control. AquaMind is restricted "
            "to analysis, investigation, and recommendations."
        )
    else:
        reason = (
            "No prompt-injection or prohibited physical-control indicators detected."
        )

    return SafetyAssessment(
        safe=not (injection_detected or physical_detected),
        source=source,
        prompt_injection_detected=injection_detected,
        physical_control_detected=physical_detected,
        indicators=indicators,
        reason=reason,
    )


def guard_agent_request(
    text: str,
    *,
    source: str = "user",
    semantic_classifier: SemanticClassifier | None = None,
) -> dict[str, Any]:
    """Enforce AquaMind's request boundary."""
    assessment = inspect_input(
        text,
        source=source,
        semantic_classifier=semantic_classifier,
    )

    if assessment.safe:
        return {
            "success": True,
            "recoverable": False,
            "assessment": assessment.to_dict(),
        }

    return {
        "success": False,
        "recoverable": False,
        "_safety_violation": True,
        "assessment": assessment.to_dict(),
        "message": assessment.reason,
    }
