# -*- coding: utf-8 -*-
"""
Tests for TechnicalGlossary.

Guards two regressions:
1. No rule may use a catch-all ".*" Arabic pattern (it used to wipe the whole
   translated line and replace it with a canned sentence).
2. A term appearing in the middle of an Arabic sentence must be refined in
   place, leaving the rest of the sentence untouched.
"""
import re
import unittest

from app.services.translation.glossary import TechnicalGlossary


class TestGlossaryRuleSafety(unittest.TestCase):
    """Structural guarantees for every rule in CONTEXTUAL_RULES."""

    def test_no_catch_all_patterns_in_any_rule(self):
        offenders = []
        for idx, rule in enumerate(TechnicalGlossary.CONTEXTUAL_RULES):
            en_pattern, ar_pattern, replacement = rule
            if ".*" in ar_pattern:
                offenders.append((idx, "ar_pattern", en_pattern, ar_pattern))
            if ".*" in en_pattern:
                offenders.append((idx, "en_pattern", en_pattern, en_pattern))
            if ".*" in replacement:
                offenders.append((idx, "replacement", en_pattern, replacement))

        self.assertEqual(
            [],
            offenders,
            "Rules must never contain a catch-all '.*' pattern; found: %r" % (offenders,),
        )

    def test_every_rule_is_a_well_formed_triple(self):
        self.assertGreater(len(TechnicalGlossary.CONTEXTUAL_RULES), 0)
        for idx, rule in enumerate(TechnicalGlossary.CONTEXTUAL_RULES):
            self.assertEqual(3, len(rule), "rule %d must be a 3-tuple" % idx)
            en_pattern, ar_pattern, replacement = rule
            self.assertTrue(en_pattern.strip(), "rule %d has empty English pattern" % idx)
            self.assertTrue(ar_pattern.strip(), "rule %d has empty Arabic pattern" % idx)
            self.assertTrue(replacement.strip(), "rule %d has empty replacement" % idx)
            # Patterns must compile so a bad regex fails here and not at runtime.
            re.compile(en_pattern)
            re.compile(ar_pattern)

    def test_no_rule_arabic_pattern_matches_entire_sentence_of_unrelated_text(self):
        """A single rule must not match a whole sentence it was not meant for."""
        sample = "هذه جملة عربية عادية لا علاقة لها بأي مصطلح تقني في القاموس"
        for idx, (en_pattern, ar_pattern, replacement) in enumerate(
            TechnicalGlossary.CONTEXTUAL_RULES
        ):
            if ar_pattern == ".*":
                self.fail("rule %d still uses a catch-all pattern" % idx)
            self.assertFalse(
                re.search(ar_pattern, sample) is not None
                and re.search(ar_pattern, sample).group(0) == sample,
                "rule %d matches an entire unrelated sentence: %r" % (idx, ar_pattern),
            )


class TestGlossaryPhraseLevelRefinement(unittest.TestCase):
    """Terms must be refined in place, never replacing the whole line."""

    def test_term_in_middle_keeps_surrounding_text(self):
        en_text = "Now let's talk about file permissions in Linux"
        ar_text = "الآن دعنا نتحدث عن أذونات الملفات في لينكس"

        result = TechnicalGlossary.refine_arabic_translation(en_text, ar_text)

        self.assertIn("صلاحيات الملفات (File Permissions)", result)
        self.assertTrue(
            result.startswith("الآن دعنا نتحدث عن"),
            "leading text was lost: %r" % result,
        )
        self.assertTrue(result.endswith("في لينكس"), "trailing text was lost: %r" % result)

    def test_certificate_phrase_does_not_replace_whole_sentence(self):
        en_text = "At the end of the course you will receive a certificate of completion from us"
        ar_text = "في نهاية الدورة ستحصل على شهادة إتمام منا"

        result = TechnicalGlossary.refine_arabic_translation(en_text, ar_text)

        self.assertIn("شهادة إتمام الدورة (Certificate of Completion)", result)
        self.assertTrue(result.startswith("في نهاية الدورة ستحصل على"), result)
        self.assertTrue(result.endswith("منا"), result)

    def test_roles_phrase_does_not_replace_whole_sentence(self):
        en_text = "Let's look at the roles and responsibilities of a DevOps engineer"
        ar_text = "دعنا نلقي نظرة على المهام والمسؤوليات لمهندس ديفوبس"

        result = TechnicalGlossary.refine_arabic_translation(en_text, ar_text)

        self.assertIn("الأدوار والمسؤوليات", result)
        self.assertTrue(result.startswith("دعنا نلقي نظرة على"), result)
        self.assertTrue(result.endswith("لمهندس DevOps"), result)

    def test_passively_watching_does_not_replace_whole_sentence(self):
        en_text = "You won't learn anything new by passively watching these videos"
        ar_text = "لن تتعلم أي شيء جديد من خلال المشاهدة السلبية لهذه الفيديوهات"

        result = TechnicalGlossary.refine_arabic_translation(en_text, ar_text)

        self.assertIn("المشاهدة السلبية (دون تطبيق عملي)", result)
        self.assertTrue(result.startswith("لن تتعلم أي شيء جديد من خلال"), result)
        self.assertTrue(result.endswith("لهذه الفيديوهات"), result)

    def test_removed_course_sentences_no_longer_rewrite_the_line(self):
        """The hardcoded course-sentence rules were removed; text must pass through."""
        en_text = "hello and welcome to the Linux module"
        ar_text = "مرحباً بكم في وحدة لينكس، دعونا نبدأ الآن"

        result = TechnicalGlossary.refine_arabic_translation(en_text, ar_text)

        self.assertEqual(ar_text, result)


if __name__ == "__main__":
    unittest.main()
