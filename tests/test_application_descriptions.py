import unittest
from g2500_aldl.vehicle_catalog import (
    APPLICATIONS,Application,application_codes,application_label,
    application_engine_description,application_engine_note,find_application,
)


class ApplicationDescriptionsTests(unittest.TestCase):
    def test_named_c1500_retains_old_saved_selection(self):
        from g2500_aldl.vehicle_catalog import C1500_APPLICATION
        a=next(a for a in APPLICATIONS if a.description==C1500_APPLICATION)
        self.assertEqual((a.year,a.engine,a.standard),('1991','5.7L','a058'))
        self.assertIn('700R4 automatic',application_label(a))
        self.assertEqual(application_codes(a),('K','L05'))
        self.assertEqual(find_application(dict(year='1991',engine='5.7L',
            application='GMC C1500 2WD TBI / 700R4 - A058',data_standard='a058')),a)

    def test_parisienne_alias_reuses_existing_decoder(self):
        from g2500_aldl.vehicle_catalog import PARISIENNE_APPLICATION
        from g2500_aldl.wiring import connection_notice
        from g2500_aldl.vin import narrow_by_vin
        alias=next(a for a in APPLICATIONS if a.description==PARISIENNE_APPLICATION)
        original=next(a for a in APPLICATIONS if a.year=='1985' and '(LG4)' in a.description)
        self.assertEqual((alias.year,alias.engine,alias.standard,alias.ecu),
                         (original.year,original.engine,original.standard,original.ecu))
        self.assertEqual(application_codes(alias),('H','LG4'))
        self.assertEqual(connection_notice(alias),connection_notice(original))
        self.assertIn(alias,narrow_by_vin('1G2BT69H0FX000001').applications)

    def test_all_applications_have_descriptions_and_keep_saved_identity(self):
        for a in APPLICATIONS:
            with self.subTest(application=a.description):
                self.assertTrue(application_engine_description(a))
                self.assertIn('VIN',application_engine_note(a))
                self.assertEqual(find_application(dict(year=a.year,engine=a.engine,
                    application=a.description,data_standard=a.standard)),a)

    def test_engine_code_does_not_consume_body_code(self):
        a=next(a for a in APPLICATIONS if "'E' L03 ('F' body)" in a.description)
        self.assertEqual(application_codes(a),('E','L03'))
        self.assertIn('(VIN: E)',application_label(a))
        self.assertIn("('F' body)",application_label(a))
        self.assertNotIn('VIN: F',application_label(a))

    def test_same_vin_code_has_application_specific_engine(self):
        carb=next(a for a in APPLICATIONS if 'LG4' in a.description)
        injection=next(a for a in APPLICATIONS if 'L03' in a.description and '(H)' in a.description)
        self.assertIn('carburetor',application_engine_description(carb))
        self.assertIn('throttle-body',application_engine_description(injection))

    def test_questionable_source_entry_is_not_silently_certified(self):
        a=next(a for a in APPLICATIONS if "'5' LB9" in a.description)
        self.assertIn('needs verification',application_engine_description(a))

    def test_missing_vin_is_explicit(self):
        a=next(a for a in APPLICATIONS if a.description=='1985 2.8 litre MPI')
        self.assertIn('not specified',application_engine_note(a))
