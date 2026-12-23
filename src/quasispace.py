import constants

from datetime import timedelta

from locations import Homeworld, Portal


entrance = Portal('QuasiSpace Entrance', (43.8, 637.2), (500.0, 500.0))
portal_a = Portal('Portal A', entrance.destination_coords, entrance.coords)
fixed_portals = (
    Portal('Portal B', (520.0, 514.0), (11.2, 940.9)),
    Portal('Portal C', (520.0, 540.0), (585.0, 621.3)),
    Portal('Portal D', (530.0, 528.0), (775.2, 890.6)),
    Portal('Portal E', (544.0, 532.0), (36.8, 633.2)),
    Portal('Portal F', (502.0, 460.0), (318.4, 490.6)),
    Portal('Portal G', (506.0, 474.0), (191.0, 92.6)),
    Portal('Portal H', (516.0, 466.0), (567.3, 120.7)),
    Portal('Portal I', (476.0, 458.0), (409.1, 774.8)),
    Portal('Portal J', (468.0, 464.0), (921.1, 610.4)),
    Portal('Portal K', (476.0, 496.0), (611.7, 413.1)),
    Portal('Portal L', (466.0, 514.0), (230.2, 398.8)),
    Portal('Portal M', (448.0, 504.0), (565.8, 971.2)),
    Portal('Portal N', (458.0, 492.0), (860.7, 15.1)),
    Portal('Portal O', (492.0, 492.0), (5.0, 164.7)),
    Portal('Portal P', (488.0, 538.0), (973.5, 315.3)),
)
falay = Homeworld('Falayalaralfali', (613.4, 590.0), ('Arilou',), ('Arilou',))


def entrance_open(days):
    date = constants.start_date + timedelta(days=days)
    return 17 <= date.day < 20
