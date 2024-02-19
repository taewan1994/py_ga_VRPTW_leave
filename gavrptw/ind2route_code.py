
import os
import io
import random
from csv import DictWriter
from deap import base, creator, tools
from . import BASE_DIR
from .utils_hj import make_dirs_for_file, exist, load_instance, merge_rules
import heapq
from collections import defaultdict

"""
---240221 진행 내용---
00000
---240220 진행 내용---
genaration 완료. offspring이 진행되는 코드까지 했음 
print() 시 Origin의 마지막과, Destination의 처음이 같은것 처리하는것과 
print()에서 경로를 node의 최적경로로 출력하는 코드 작업 필요


## ind2route
1. subroute_to_directions(sub_route): 형성된 subroute로 최단경로 생성 algorithm
2. check_add_subroute(sub_route, customer): 현재의 subroute에 customer를 추가할 수 있는지 check코드
3. change_customer(customer, xxx): 일단 pass
route: list() # sub_route들을 갖고있으며, ind2route에서 최종적으로 뱉어낼 list
sub_route: list() # idx를 진행하며 순간순간 customer를 담고 체크할 list, constraint를 만족할때까지 채워지며, 다 채운경우 route 리스트에 추가

### eval
calculate_cost(sub_route): [customer1, customer2,...,customerN] 이 들어왔을 때, 이것의 총 비용을 계산 (eval에서 쓰일것)

### parameters
용량, 도착시간, 거리, 복귀시간, 경과시간
demand
arrival_time
distance
return_time
elapsed_time :: elapsed_time + instance['distance_matrix'][last_customer_id][customer_id] + service_time + return_time (경과시간+거리+기다림+복귀) 
updated_arrival_time <= depart_ind_time : 해당 customer의 최종 출발시간보다 빨리 arrival 해야하니까
"""
def sub_route_to_directions(sub_route, instance):
    # 형성된 subroute로 최단경로 생성 algorithm
    pass

def check_add_subroute(sub_route, instance, customer, instance_list=[]): # [10003, 20004],instance, 30005
    # 현재의 subroute에 customer를 추가할 수 있는지 check코드
    vehicle_capacity = 100 # instance['vehicle_capacity']
    depart_due_time = instance['depart_dest']['due_time'] # destination의 due_time까진 도착해야한다
    vehicle_load ,elapsed_time ,arrival_time, last_customer_id = 0,0,0,0
    dist_matrix = instance['distance_matrix']

    # sub_route, customer = [0,1], 3 # For test --> 나중에 이 줄 지워야함

    # sub_route에 대한 용향(vihicle_load), 경과시간(elapsed_time), 도착시간(arrival_time)
    for sub_route_cust in sub_route:
        instance_customer = instance_list[sub_route_cust]
        instance_customer_1 = instance[instance_customer]
        demand = instance_customer_1['demand']
        origin_idx, destination_idx = instance_customer_1['origin'], instance_customer_1['destination'] if instance_customer_1['destination'] != 999 else -1 # 0: origin, -1: 종착지
        updated_vehicle_load = vehicle_load + demand
        depart_ind_time = instance_customer_1['due_time'] # customer의 due_time, due_time: 해당 시간을 넘겨서 출발할 수 없다
        service_time = instance_customer_1['service_time']
        return_time = dist_matrix[destination_idx][-1] # destination부터 종점까지 걸리는 time
        updated_elapsed_time = elapsed_time + dist_matrix[last_customer_id][origin_idx] + dist_matrix[origin_idx][destination_idx] + service_time + return_time
        # destination_idx] + service_time + return_time
        updated_arrival_time_origin = arrival_time + dist_matrix[last_customer_id][origin_idx]
        updated_arrival_time_dest = updated_arrival_time_origin + dist_matrix[origin_idx][destination_idx] + service_time
        # destination_idx] + service_time
        elapsed_time = updated_elapsed_time - return_time
        arrival_time = updated_arrival_time_dest
        vehicle_load = updated_vehicle_load
        last_customer_id = destination_idx

        assert (updated_vehicle_load <= vehicle_capacity) and (updated_elapsed_time <= depart_due_time) and (updated_arrival_time_origin <= depart_ind_time), "있을 수 없는 상황입니다. 있어선 안되는 상황입니다."

    now_customer_idx = instance_list[customer]
    instance_now = instance[now_customer_idx]
    origin_idx, destination_idx = instance_now['origin'], instance_now['destination'] if instance_now['destination'] != 999 else -1  # 0: origin, -1: 종착지
    updated_vehicle_load = vehicle_load + instance_now['demand']
    depart_ind_time = instance_now['due_time']  # customer의 due_time, due_time: 해당 시간을 넘겨서 출발할 수 없다
    service_time = instance_now['service_time']
    return_time = dist_matrix[destination_idx][-1]  # destination부터 종점까지 걸리는 time

    updated_elapsed_time = elapsed_time + dist_matrix[last_customer_id][origin_idx] + dist_matrix[origin_idx][destination_idx] + service_time + return_time
    updated_arrival_time_origin = arrival_time + dist_matrix[last_customer_id][origin_idx]
    updated_arrival_time_dest = updated_arrival_time_origin + dist_matrix[origin_idx][destination_idx] + service_time
    # destination_idx] + service_time
    elapsed_time = updated_elapsed_time - return_time
    arrival_time = updated_arrival_time_dest
    vehicle_load = updated_vehicle_load
    last_customer_id = destination_idx

    if (updated_vehicle_load <= vehicle_capacity) and (updated_elapsed_time <= depart_due_time) and (updated_arrival_time_origin <= depart_ind_time):
        # 현재 sub_route에 customer를 추가할 수 있는경우
        return True
    else: # 추가할 수 없는 경우
        return False
def change_customer(customer): pass
def ind2route(individual, instance, instance_list=[]):
    route, vehicle_capacity, depart_due_time = [], instance['vehicle_capacity'], instance['depart_dest']['due_time']
    # Initialize a sub-route
    sub_route, vehicle_load, arrival_time, elapsed_time, last_customer_id = [], 0, 0, 0, 0
    dist_matrix = instance['distance_matrix']
    idx = 0
    # For test
    # individual = [0,1,2,3]
    while idx < len(individual) :
        if check_add_subroute(sub_route, instance, individual[idx], instance_list):
            sub_route.append(individual[idx])
        else:
            route.append(sub_route)
            # Initialize a new sub-route and add to it
            # sub_route 초기화 초기화 초기화
            sub_route=[individual[idx]]
        last_customer_id = individual[idx]
        idx+=1
    if sub_route != []: route.append(sub_route)
    return route






# def sub_route_to_minimum_cost_path(sub_route, instance, instance_list=[]):
#     node_list = set()
#     # node_list.add(0)
#     dist_matrix = instance['distance_matrix']
#     graph = {}
#     starting_point = 0
#     # graph = {
#     #     'A': {'B': 8, 'C': 1, 'D': 2},
#     #     'B': {},
#     #     'C': {'B': 5, 'D': 2},
#     #     'D': {'E': 3, 'F': 5},
#     #     'E': {'F': 1},
#     #     'F': {'A': 5}
#     # }
#     # init node_list
#     for idx, instance_idx in enumerate(sub_route): # 먼저 sub_route 에 존재하는 customer에 대한 origin, destination 처리
#         inst = instance_list[instance_idx]
#         ori, dest = list(map(int, inst.split('_')[-1].split('000')))
#         node_list.add(ori)
#         node_list.add(dest if dest!=999 else -1)
#         if idx==0: starting_point = ori
#
#     # make graph
#     for ori in node_list:
#         for dest in node_list:
#             graph[ori] = {destination: dist_matrix[ori][destination] for destination in list(filter(lambda x: x != ori, node_list))}
#     distances, shortest_path = dijkstra(graph, 0)
#     print(distances)
#     return shortest_path
#
# def dijkstra(graph, start):
#     distances = {node: float('inf') for node in graph}  # start로 부터의 거리 값을 저장하기 위함
#     distances[start] = 0  # 시작 값은 0이어야 함
#     queue = []
#     heapq.heappush(queue, [distances[start], start])  # 시작 노드부터 탐색 시작 하기 위함.
#     path = []
#     while queue:  # queue에 남아 있는 노드가 없으면 끝
#         current_distance, current_destination = heapq.heappop(queue)  # 탐색 할 노드, 거리를 가져옴.
#
#         if distances[current_destination] < current_distance:  # 기존에 있는 거리보다 길다면, 볼 필요도 없음
#             continue
#
#         for new_destination, new_distance in graph[current_destination].items():
#             distance = current_distance + new_distance  # 해당 노드를 거쳐 갈 때 거리
#             if distance < distances[new_destination]:  # 알고 있는 거리 보다 작으면 갱신
#                 distances[new_destination] = distance
#                 heapq.heappush(queue, [distance, new_destination])  # 다음 인접 거리를 계산 하기 위해 큐에 삽입
#         path.append(current_destination)
#     return distances, path
