from unittest.mock import MagicMock, patch

from astropy.table import Table
from django.test import tag, TestCase
from pyvo.dal.exceptions import DALQueryError, DALServiceError

from tom_dataservices.data_services.simbad import SimbadDataService
from tom_dataservices.dataservices import QueryServiceError


class TestSimbadDataService(TestCase):
    def setUp(self):
        # The working server and the SIMBAD instances are cached on the class, so each test starts without them.
        servers = ['simbad.idia.ac.za', 'simbad.cds.unistra.fr', 'simbad.harvard.edu']
        for attribute, value in (('servers', servers), ('current_server', servers[0]), ('simbad_instances', {})):
            patcher = patch.object(SimbadDataService, attribute, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        simbad_patcher = patch('tom_dataservices.data_services.simbad.Simbad')
        self.mock_simbad_class = simbad_patcher.start()
        self.addCleanup(simbad_patcher.stop)
        self.ds = SimbadDataService()

    def test_failing_servers_are_skipped(self):
        unreachable, busy, working = MagicMock(), MagicMock(), MagicMock()
        unreachable.add_votable_fields.side_effect = DALServiceError('404 Client Error')
        busy.add_votable_fields.side_effect = DALQueryError('TAP service too busy!')
        working.query_object.return_value = Table({'main_id': ['M  31'], 'ra': [10.68], 'dec': [41.27]})
        self.mock_simbad_class.side_effect = [unreachable, busy, working]

        results = self.ds.query_service({'search_term': 'M31'})

        self.assertEqual(results['main_id'][0], 'M  31')
        self.assertEqual(unreachable.server, 'simbad.idia.ac.za')
        self.assertEqual(working.server, 'simbad.harvard.edu')
        self.assertEqual(SimbadDataService.current_server, 'simbad.harvard.edu')

    def test_all_servers_failing(self):
        self.mock_simbad_class.return_value.add_votable_fields.side_effect = DALQueryError('TAP service too busy!')

        with self.assertRaises(QueryServiceError):
            self.ds.query_service({'search_term': 'M31'})


@tag('canary')
class TestSimbadDataServiceCanary(TestCase):
    def setUp(self):
        self.ds = SimbadDataService()

    def test_query(self):
        query_parameters = {'search_term': 'M31'}
        target_results = self.ds.query_targets(query_parameters)
        target = self.ds.to_target(target_results[0])
        target.save(names=getattr(target, 'extra_names', []))
        self.assertEqual(target.name, 'M31')
        self.assertAlmostEqual(target.ra, 10.68, places=2)
        self.assertAlmostEqual(target.dec, 41.27, places=2)
