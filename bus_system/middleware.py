from bus_system.models import BusLocation



class DriverLocationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        if (request.user.is_authenticated and
                hasattr(request.user, 'driver') and
                request.method == 'POST'):

            lat = request.POST.get('lat')
            lng = request.POST.get('lng')

            if lat and lng:
                BusLocation.objects.create(
                    driver=request.user.driver,
                    latitude=lat,
                    longitude=lng
                )

        return response