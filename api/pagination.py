"""The API's pages: 20 results each, up to 100 with `page_size`."""

from rest_framework.pagination import PageNumberPagination


class HubPagination(PageNumberPagination):
    """`?page=` and `?page_size=` (at most `max_page_size`). A page past the end is a 404."""

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100
