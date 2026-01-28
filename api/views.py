from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status, serializers
from drf_spectacular.utils import extend_schema, OpenApiParameter, inline_serializer
from drf_spectacular.types import OpenApiTypes
from api.route_planner import RoutePlannerService


@extend_schema(
    summary="Calculate optimized route",
    description="Calculate a fuel-optimized driving route between two locations. Returns route geometry, total distance, fuel cost, and optimal gas station stops.",
    parameters=[
        OpenApiParameter(
            name='start',
            type=OpenApiTypes.STR,
            location=OpenApiParameter.QUERY,
            description='Starting location (e.g., "New York, NY")',
            required=True,
        ),
        OpenApiParameter(
            name='finish',
            type=OpenApiTypes.STR,
            location=OpenApiParameter.QUERY,
            description='Destination location (e.g., "Boston, MA")',
            required=True,
        ),
    ],
    responses={
        200: inline_serializer(
            name='RouteResponse',
            fields={
                'route_geometry': serializers.JSONField(),
                'total_distance_miles': serializers.FloatField(),
                'total_fuel_cost': serializers.FloatField(),
                'fuel_stops': serializers.JSONField(),
            }
        ),
        400: inline_serializer(
            name='ErrorResponse',
            fields={
                'error': serializers.CharField(),
            }
        ),
    },
    tags=['Route Planning']
)
@api_view(['GET'])
def calculate_route(request):
    """
    API endpoint to calculate fuel-optimized route.
    
    Query Parameters:
        start: Starting location (address string)
        finish: Destination location (address string)
        
    Returns:
        JSON response with route details, fuel stops, and total cost
    """
    # Get query parameters
    start = request.GET.get('start')
    finish = request.GET.get('finish')
    
    # Validate inputs
    if not start or not finish:
        return Response(
            {
                'error': 'Both "start" and "finish" parameters are required',
                'example': '/api/route?start=New York, NY&finish=Austin, TX'
            },
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        # Initialize route planner service
        planner = RoutePlannerService()
        
        # Calculate optimized route
        result = planner.calculate_route(start, finish)
        
        return Response(result, status=status.HTTP_200_OK)
        
    except ValueError as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_400_BAD_REQUEST
        )
    except Exception as e:
        return Response(
            {'error': f'An error occurred: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@extend_schema(
    summary="Health check",
    description="Check API health status and see how many fuel stations are loaded in the database.",
    responses={
        200: inline_serializer(
            name='HealthResponse',
            fields={
                'status': serializers.CharField(),
                'fuel_stations_loaded': serializers.IntegerField(),
                'message': serializers.CharField(),
            }
        ),
    },
    tags=['System']
)
@api_view(['GET'])
def health_check(request):
    """
    Simple health check endpoint.
    """
    from api.models import FuelStation
    
    station_count = FuelStation.objects.count()
    
    return Response({
        'status': 'healthy',
        'fuel_stations_loaded': station_count,
        'message': 'Fuel Optimization API is running'
    })
