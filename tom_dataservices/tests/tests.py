from django import forms
from django.test import TestCase
from typing import List
from unittest import mock

from django.contrib.auth.models import User
from django.urls import reverse
from django.core.cache import cache

from tom_targets.tests.factories import SiderealTargetFactory
from tom_dataservices.dataservices import DataService, MissingDataException, NotConfiguredError
from tom_dataservices.forms import BaseQueryForm
from tom_targets.models import Target
from tom_dataproducts.models import ReducedDatum


test_query_results = {
    'ra': 24,
    'dec': 77,
    'name': 'faketarget',
    'type': 'SIDEREAL',
    'alternate_names': ['a-faketarget', 'b-faketarget'],
}


class TestDataServiceForm(BaseQueryForm):
    """ A DataService must implement a form in order to be displayed in a TOM.
    They should subclass `BaseQueryForm`. This test form will only have one field.
    """
    name = forms.CharField(required=True)


class TestDataService(DataService):
    name = 'TEST'
    service_notes = "This is a test DataService."

    def query_service(self, term):
        if term == 'notfound':
            raise MissingDataException
        self.query_results = test_query_results
        return self.query_results

    def query_targets(self, term, **kwargs) -> List[dict]:
        result = self.query_service(term)
        return [{
            **result,
            'aliases': result['alternate_names'],
        }]

    @classmethod
    def get_form_class(cls):
        return TestDataServiceForm

    def create_target_from_query(self, query_results, **kwargs):
        return Target(
            name=query_results['name'],
            type=query_results['type'],
            ra=query_results['ra'],
            dec=query_results['dec'],
        )

    @classmethod
    def configuration(cls):
        return {
            'api_key': '1234567890',
        }

    def build_query_parameters_from_target(self, target):
        return target.name

    def query_spectroscopy(self, query_parameters, **kwargs):
        return [{'m': n} for n in range(100)]

    def create_reduced_datums_from_query(self, target, data, data_type='photometry', **kwargs):
        reduced_datums = []
        for datum in data:
            reduced_datum, __ = ReducedDatum.objects.get_or_create(
                target=target,
                data_type=data_type,
                source_name='Antares',
                value=datum
            )
            reduced_datums.append(reduced_datum)
        return reduced_datums


class EmptyTestDataService(DataService):
    name = 'TEST'
    service_notes = "This is a test DataService."

    def query_service(self, term):
        if term == 'notfound':
            raise MissingDataException
        self.query_results = test_query_results
        return


class TestDataServiceClass(TestCase):
    """
    Test the functionality of the DataService class via the TestDataService.
    """
    def setUp(self):
        self.target = SiderealTargetFactory.create()

    def test_query_service(self):
        new_test_query = TestDataService()
        self.assertEqual(new_test_query.query_results, {})
        new_test_query.query_service('mytarget')
        self.assertEqual(new_test_query.query_results, test_query_results)

    def test_credentials(self):
        self.assertEqual(TestDataService().get_credentials(), '1234567890')

    def test_to_target(self):
        new_test_query = TestDataService()
        # Show to_target() returns error with no query_results
        with self.assertRaises(MissingDataException):
            new_test_query.to_target()
        # Show to_target() works with the default query_results
        target_results = new_test_query.query_targets('mytarget')
        target = new_test_query.to_target(target_result=target_results[0])
        self.assertEqual(target.name, test_query_results['name'])
        # Show to_target() works independently of the query.
        new_test_query_results = test_query_results.copy()
        new_test_query_results['name'] = 'target2'
        target2 = new_test_query.to_target(new_test_query_results)
        self.assertEqual(target2.name, 'target2')

    def test_to_target_with_aliases(self):
        new_test_query = TestDataService()
        target_results = new_test_query.query_targets('mytarget')
        target = new_test_query.to_target(target_results[0])
        self.assertEqual(target.aliases.count(), 2)

    def test_to_target_with_aliases_duplicates(self):
        new_test_query = TestDataService()
        target_results = new_test_query.query_targets('mytarget')
        _ = new_test_query.to_target(target_results[0])
        target_results = new_test_query.query_targets('mytarget')
        target = new_test_query.to_target(target_results[0])
        self.assertEqual(target.aliases.count(), 2)

    def test_to_alias_direct_duplicates(self):
        new_test_query = TestDataService()
        target_results = new_test_query.query_targets('mytarget')
        target = new_test_query.to_target(target_results[0])
        new_test_query.to_aliases(target, ["a-faketarget", "b-faketarget"])
        self.assertEqual(target.aliases.count(), 2)

    def test_query_reduced_data(self):
        new_test_query = TestDataService()
        # Make sure we are making the right kind of data (only have spectroscopy)
        reduced_data = new_test_query.query_reduced_data(self.target)
        self.assertFalse(reduced_data['photometry'])
        self.assertTrue(reduced_data['spectroscopy'])
        # Show Reduced datums are created in right amount
        new_test_query.to_reduced_datums(self.target, reduced_data)
        reduced_datums = ReducedDatum.objects.filter(target=self.target)
        original_reduced_datum_count = reduced_datums.count()
        self.assertEqual(original_reduced_datum_count, len(reduced_data['spectroscopy']))
        self.assertEqual(reduced_datums[0].data_type, 'spectroscopy')
        # Show no extra reduced datums are made when running again.
        new_test_query.to_reduced_datums(self.target, reduced_data)
        self.assertEqual(ReducedDatum.objects.filter(target=self.target).count(), original_reduced_datum_count)


class TestUnimplementedDataServiceClass(TestCase):
    """
    Test the functionality of a DataService with unimplemented methods.
    """

    def test_no_create_data_product_from_query(self):
        new_test_query = EmptyTestDataService()
        # Show to_data_product() returns error when create_data_product_from_query undefined
        with self.assertRaises(NotImplementedError):
            new_test_query.to_data_product(test_query_results)

    def test_no_create_target_from_query(self):
        new_test_query = EmptyTestDataService()
        # Show to_data_product() returns error when create_data_product_from_query undefined
        with self.assertRaises(NotImplementedError):
            new_test_query.to_target(test_query_results)

    def test_no_create_reduced_datums_from_query(self):
        new_test_query = EmptyTestDataService()
        # Show to_data_product() returns error when create_data_product_from_query undefined
        with self.assertRaises(MissingDataException):
            new_test_query.to_reduced_datums(test_query_results)

    def test_no_urls(self):
        urls = EmptyTestDataService().get_urls()
        self.assertEqual(urls, ['base_url', 'info_url'])
        self.assertEqual(EmptyTestDataService().get_urls('not_a_url', 'fake_url.com'), 'fake_url.com')

    def test_no_configs(self):
        with self.assertRaises(NotConfiguredError):
            EmptyTestDataService().get_configuration()


class TestCreateTargetFromQueryView(TestCase):
    """
    Test the functionality of the DataService class via the TestDataService.
    """

    def setUp(self):
        user = User.objects.create(username='testuser')
        self.client.force_login(user)

    @mock.patch('tom_dataservices.views.get_data_service_class')
    def test_create_targets_with_repeat_aliases(self, mock_dataservice):
        mock_dataservice.return_value = TestDataService
        # Save a target with an alias
        data = {
            'data_service': ['Test'],
            'query_id': 3,
            'selected_results': ['0']
        }
        results = [
            {'ra': 10,
             'dec': 10,
             'name': 'Test',
             'type': 'sidereal',
             'aliases': ['other_name']
             }
        ]
        for (i,result) in enumerate(results):
            cache.set(f'result_{i}', result, 60)
        response = self.client.post(reverse('tom_dataservices:create-target'), data)
        targets = Target.objects.all()
        # Expect 1 new target/query result
        self.assertEqual(len(results), targets.count())
        cache.clear()

        # Re-run the query, but find 3 new targets, one with the same alias as the existing target
        data2 = {
            'data_service': ['Test'],
            'query_id': 3,
            'selected_results': ['0','1','2']
        }
        results2 = [
            {'ra': 10,'dec': 10, 'name': 'Test4', 'type': 'sidereal', 'aliases': ['new_name', 'other_name']},
            {'ra': 11,'dec': 11, 'name': 'Test2', 'type': 'sidereal', 'aliases': ['yet_other_name']},
            {'ra': 11,'dec': 11, 'name': 'Test3', 'type': 'sidereal', 'aliases': ['Bob']},
        ]
        for (i,result) in enumerate(results2):
            cache.set(f'result_{i}', result, 60)
        response = self.client.post(reverse('tom_dataservices:create-target'), data2)
        targets = Target.objects.all()
        # Expect to have 3 targets since 1st one is ignored.
        self.assertEqual(len(results2), targets.count())
        cache.clear()
