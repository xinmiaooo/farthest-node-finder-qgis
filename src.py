import geopandas as gpd
import networkx as nx
from PyQt5.QtGui import QColor
from qgis.core import QgsProject, QgsSymbol, QgsVectorLayer
from shapely.geometry import LineString, MultiLineString, Point


def search_path_to_farthest_node(
    start_point: gpd.GeoDataFrame, road: gpd.GeoDataFrame
) -> gpd.GeoDataFrame:
    # 道路データをNetworkXのグラフに変換
    G = nx.Graph()
    for line in road.geometry:
        if isinstance(line, (LineString, MultiLineString)):
            lines = [line] if isinstance(line, LineString) else list(line.geoms)
            for segment_line in lines:
                coords = list(segment_line.coords)
                edges = [(coords[i], coords[i + 1]) for i in range(len(coords) - 1)]
                G.add_edges_from(edges, weight=segment_line.length)

    # start-pointに最も近いノードを見つける
    def find_nearest_node(point, graph):
        nearest_node = None
        min_distance = float("inf")
        for node in graph.nodes:
            distance = Point(node).distance(point)
            if distance < min_distance:
                min_distance = distance
                nearest_node = node
        return nearest_node

    start_node = find_nearest_node(start_point.geometry[0], G)

    # 最長経路を探索
    if start_node:
        # NetworkXの関数を使って最長経路を探索
        lengths = nx.single_source_dijkstra_path_length(G, start_node)
        farthest_node = max(lengths, key=lengths.get)
        path_to_farthest_node = nx.shortest_path(
            G, source=start_node, target=farthest_node, weight="weight"
        )

        # 最長経路をGeoJSONに変換
        path_line = LineString(path_to_farthest_node)

    else:
        path_line = LineString()
    return gpd.GeoDataFrame(geometry=[path_line])


line = gpd.read_file("path-to-data")
start_point = gpd.GeoDataFrame(
    geometry=[Point(141.3510449, 43.0675969)]
)  # coordinates of start point
longest_path = search_path_to_farthest_node(start_point, line)

longestpath_str = longest_path.to_json()
longestpath_layer = QgsVectorLayer(longestpath_str, "longest_path", "ogr")

# スタイルを設定（赤色、太さ1）
symbol = QgsSymbol.defaultSymbol(longestpath_layer.geometryType())
symbol.setColor(QColor("red"))
symbol.setWidth(1)
longestpath_layer.renderer().setSymbol(symbol)

QgsProject.instance().addMapLayer(longestpath_layer)
