"""
Unit and integration tests for the OpusTranslationService and TechnicalGlossary.
Tests terminology accuracy, code preservation, edge cases, cancellation, caching, and Argos fallback.
"""
import unittest
from unittest.mock import MagicMock, patch

from app.services.translation.argos_service import ArgosService
from app.services.translation.glossary import TechnicalGlossary
from app.services.translation.opus_service import OpusTranslationService


class TestTechnicalGlossary(unittest.TestCase):
    def test_bootcamp_terminology_refinement(self):
        # Prevent "shoes" or literal translations
        en = "Welcome to the DevOps bootcamp."
        raw_ar = "مرحبا بكم في أحذية ديفوبس."
        refined = TechnicalGlossary.refine_arabic_translation(en, raw_ar)
        self.assertIn("المعسكر التدريبي (Bootcamp)", refined)
        self.assertNotIn("أحذية", refined)

    def test_shell_and_bash_scripting_refinement(self):
        # Prevent "artillery shell notebook" or "crushing writing"
        en = "We will dive into shell scripting and bash scripting."
        raw_ar = "سنغوص في سيناريو القذيفة وكتابة السحق."
        refined = TechnicalGlossary.refine_arabic_translation(en, raw_ar)
        self.assertIn("برمجة الشل (Shell Scripting)", refined)
        self.assertIn("برمجة باش (Bash Scripting)", refined)
        self.assertNotIn("القذيفة", refined)
        self.assertNotIn("السحق", refined)

    def test_package_manager_and_repositories(self):
        # Prevent "parcel director" or "mail stores"
        en = "Learn about package managers and software repositories."
        raw_ar = "تعلم عن مُدراء الطرود ومخازن البرمجيات."
        refined = TechnicalGlossary.refine_arabic_translation(en, raw_ar)
        self.assertIn("مديرو الحزم (Package Managers)", refined)
        self.assertIn("مستودعات البرمجيات (Software Repositories)", refined)
        self.assertNotIn("الطرود", refined)

        # Singular form
        en_sg = "A package manager is required."
        raw_ar_sg = "مدير حزم مطلوب."
        refined_sg = TechnicalGlossary.refine_arabic_translation(en_sg, raw_ar_sg)
        self.assertIn("مدير الحزم (Package Manager)", refined_sg)

    def test_networking_terminology(self):
        # Prevent "social communication"
        en = "Basic networking knowledge is essential."
        raw_ar = "معارف التواصل الأساسية ضرورية."
        refined = TechnicalGlossary.refine_arabic_translation(en, raw_ar)
        self.assertIn("المعرفة بالشبكات (Networking)", refined)
        self.assertNotIn("التواصل", refined)

    def test_command_line_interface(self):
        # Prevent "line of command/leadership"
        en = "Work on the command line interface."
        raw_ar = "العمل على واجهة خط القيادة."
        refined = TechnicalGlossary.refine_arabic_translation(en, raw_ar)
        self.assertIn("واجهة سطر الأوامر (CLI)", refined)
        self.assertNotIn("خط القيادة", refined)

    def test_punctuation_and_whitespace_cleaning(self):
        en = "Test punctuation."
        raw_ar = "  نص تجريبي ، مع   فراغات زائدة .  "
        refined = TechnicalGlossary.refine_arabic_translation(en, raw_ar)
        self.assertEqual(refined, "نص تجريبي، مع فراغات زائدة.")

    def test_problematic_segments_refinement(self):
        # Segment 1: Natural greeting, no duplicate "مرحبا ومرحبا بكم"
        s1_en = "Hello and welcome to the Linux module."
        s1_ar = TechnicalGlossary.refine_arabic_translation(s1_en, "مرحباً ومرحباً بكم في وحدة لينكس")
        self.assertIn("أهلاً ومرحبا بكم", s1_ar)
        self.assertNotIn("مرحباً ومرحباً بكم", s1_ar)

        # Segment 10: Subject "المطورون" and natural phrasing
        s10_en = "developers will need to get their Linux essentials right before you can get started"
        s10_ar = TechnicalGlossary.refine_arabic_translation(s10_en, "يحتاج إلى الحصول على أساسيات لينكس قبل يمكنك البدء")
        self.assertIn("المطورون", s10_ar)
        self.assertNotIn("قبل يمكنك البدء", s10_ar)

        # Segment 21: Correct Arabic word order for CLI
        s21_en = "working with Linux command line interface."
        s21_ar = TechnicalGlossary.refine_arabic_translation(s21_en, "العمل مع لينكس واجهة سطر الأوامر (CLI).")
        self.assertIn("في التعامل مع واجهة سطر الأوامر (CLI) الخاصة بـ Linux", s21_ar)

        # Segment 31: "الصلاحيات" instead of archaic "الأذون"
        s31_en = "Another very important topic in Linux is users and permissions."
        s31_ar = TechnicalGlossary.refine_arabic_translation(s31_en, "موضوع آخر مهم جدا في لينكس هو المستخدمون والأذون.")
        self.assertIn("الصلاحيات", s31_ar)
        self.assertNotIn("الأذون", s31_ar)

        # Segment 39: "لتنظيم الكود", "الدوال (Functions)", "مدخلات المستخدم"
        s39_en = "how to read user input, concept of loops and how to use functions to structure your code"
        s39_ar = TechnicalGlossary.refine_arabic_translation(s39_en, "كيفية قراءة مدخلات مدخل المستخدم ، ومفهوم الحلقات وكيفية استخدام المهام لتهييك شفرة")
        self.assertIn("لتنظيم الكود", s39_ar)
        self.assertIn("الدوال (Functions)", s39_ar)
        self.assertNotIn("لتهييك شفرة", s39_ar)

        # Segment 49: "SSH" latin preserved, "الخوادم البعيدة" grammatically correct
        s49_en = "So you will need to know about SSH or secure shell, which is a tool for connecting to remote servers."
        s49_ar = TechnicalGlossary.refine_arabic_translation(s49_en, "لذا ستحتاج إلى معرفة عن SHS أو قذيفة آمنة ، وهي أداة للربط إلى خوادم بعيد.")
        self.assertIn("SSH", s49_ar)
        self.assertIn("الخوادم البعيدة", s49_ar)
        self.assertNotIn("خوادم بعيد", s49_ar)


class TestOpusTranslationService(unittest.TestCase):
    def test_empty_and_whitespace_handling(self):
        self.assertEqual(OpusTranslationService.translate_single(""), "")
        self.assertEqual(OpusTranslationService.translate_single("   "), "")

    def test_model_caching(self):
        # Model should be loaded and cached across calls
        OpusTranslationService.load_model()
        t1 = OpusTranslationService._translator
        sp1 = OpusTranslationService._sp_src
        self.assertIsNotNone(t1)
        self.assertIsNotNone(sp1)

        OpusTranslationService.load_model()
        self.assertIs(OpusTranslationService._translator, t1)
        self.assertIs(OpusTranslationService._sp_src, sp1)

    def test_translate_single_live_sentence(self):
        res = OpusTranslationService.translate_single("Hello and welcome to the Linux module.")
        self.assertIn("مرحبا", res)
        self.assertIn("لينكس", res)

    def test_translate_segments_in_place_mutation_and_timestamps(self):
        segments = [
            {"start": 0.0, "end": 2.5, "text": "Hello world."},
            {"start": 2.5, "end": 5.0, "text": "This is a Linux test."},
        ]
        result = OpusTranslationService.translate(segments)
        self.assertIs(result, segments)
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["start"], 0.0)
        self.assertEqual(result[0]["end"], 2.5)
        self.assertEqual(result[1]["start"], 2.5)
        self.assertEqual(result[1]["end"], 5.0)
        self.assertNotEqual(result[0]["text"], "Hello world.")

    def test_cancellation_during_batch(self):
        segments = [
            {"start": 0.0, "end": 1.0, "text": "First line."},
            {"start": 1.0, "end": 2.0, "text": "Second line."},
            {"start": 2.0, "end": 3.0, "text": "Third line."},
        ]
        calls = 0

        def should_cancel():
            nonlocal calls
            calls += 1
            return calls >= 2

        with self.assertRaises(InterruptedError):
            OpusTranslationService.translate(segments, cancel_check=should_cancel)

        # First line translated, second or third stopped
        self.assertNotEqual(segments[0]["text"], "First line.")
        self.assertEqual(segments[2]["text"], "Third line.")


class TestTranslationCoordinatorRouting(unittest.TestCase):
    def test_argos_service_routes_en_to_ar_to_opus(self):
        segments = [{"start": 0.0, "end": 1.0, "text": "Hello world."}]
        with patch.object(OpusTranslationService, "translate", return_value=segments) as mock_opus:
            res = ArgosService.translate(segments, "en", "ar")
            mock_opus.assert_called_once()
            self.assertIs(res, segments)

    def test_argos_service_fallback_when_opus_fails(self):
        segments = [{"start": 0.0, "end": 1.0, "text": "Hello world."}]
        with patch.object(OpusTranslationService, "translate", side_effect=RuntimeError("OPUS crashed")):
            with patch("app.services.translation.argos_service.translate_local", return_value=segments) as mock_argos:
                res = ArgosService.translate(segments, "en", "ar")
                mock_argos.assert_called_once()
                self.assertIs(res, segments)

    def test_argos_service_preserves_argos_for_other_languages(self):
        segments = [{"start": 0.0, "end": 1.0, "text": "Hello world."}]
        with patch("app.services.translation.argos_service.translate_local", return_value=segments) as mock_argos:
            with patch.object(OpusTranslationService, "translate") as mock_opus:
                res = ArgosService.translate(segments, "en", "fr")
                mock_opus.assert_not_called()
                mock_argos.assert_called_once()
                self.assertIs(res, segments)


if __name__ == "__main__":
    unittest.main()
