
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
# 평균 재차인원: 총 재차인원(sum of 승차 - sum of 하차) / 정류장 수
def get_fixed_route_result(sub_route, instance, instance_list, costs, is_odod):

    # 형성된 subroute로 최단경로 생성 algorithm O-D-O-D-O-D
    total_cost, arrival_time, elapsed_time = 0, 0, 0
    dist_matrix = instance['distance_matrix']
    unit_cost, init_cost, wait_cost, delay_cost = costs  # costs = [unit_cost, init_cost, wait_cost, delay_cost]
    fixed_final_route, fixed_sub_route_distance, fixed_sub_route_time_cost, fixed_sub_route_transport_cost = [0,], 0, 0, 0
    time_costs = []
    last_customer_id = 0
    total_demand, vehicle_load, updated_vehicle_load = 0, 0, 0
    for instance_idx in sub_route:
        instance_customer_name = instance_list[instance_idx]
        instance_customer = instance[instance_customer_name]
        origin_idx, destination_idx = instance_customer['origin'], instance_customer['destination'] if instance_customer['destination'] != 99999 else -1  # 0: origin, -1: 종착지
        demand, service_time = instance_customer['demand'], instance_customer['service_time']
        total_demand += demand
        updated_vehicle_load = vehicle_load + demand
        return_time = dist_matrix[destination_idx][-1]


        updated_elapsed_time = elapsed_time + dist_matrix[last_customer_id][origin_idx] + dist_matrix[origin_idx][destination_idx] + service_time + return_time
        updated_arrival_time_origin = arrival_time + dist_matrix[last_customer_id][origin_idx]
        updated_arrival_time_dest = updated_arrival_time_origin + dist_matrix[origin_idx][destination_idx] + service_time
        elapsed_time = updated_elapsed_time - return_time
        arrival_time = updated_arrival_time_dest
        # time_cost는 update된 arrival time이 현재 Origin에 도착한 순간의 값으로 계산해줌
        time_costs.append(wait_cost * max(instance_customer['ready_time'] - updated_arrival_time_origin, 0) + delay_cost * max(updated_arrival_time_origin - instance_customer['due_time'], 0))
        vehicle_load = updated_vehicle_load
        fixed_sub_route_distance += dist_matrix[last_customer_id][origin_idx] + dist_matrix[origin_idx][destination_idx]
        last_customer_id = destination_idx
        fixed_final_route.extend([origin_idx, destination_idx])

    if fixed_final_route[-1] != -1: # 현재의 ODODOD에서는 99999(Destination)을 가지않고있었던 경우
        last_node = fixed_final_route[-1]
        GOTOHOME_Distance = dist_matrix[last_node][-1]
        fixed_final_route.append(-1)
        fixed_sub_route_distance+=GOTOHOME_Distance


    # Distance 관련 계산
    # Calculate transport cost (운영비용)
    sub_route_transport_cost = init_cost + unit_cost * fixed_sub_route_distance
    # Obtain sub-route cost (통행비용 -- 차량수에따른 추가비용은 eval_vrptw에서 처리해주므로 여기선 X )
    fixed_sub_route_time_cost = sum(time_costs)

    # Calculate transport cost (운영비용)
    sub_route_distance = fixed_sub_route_distance
    fixed_sub_route_transport_cost = init_cost + unit_cost * sub_route_distance

    # 평균 재차인원
    평균재차인원 = total_demand / len(sub_route)

    return fixed_final_route, fixed_sub_route_distance, fixed_sub_route_time_cost, fixed_sub_route_transport_cost

def check_add_subroute(sub_route, instance, customer, instance_list): # [10003, 20004],instance, 30005
    # 현재의 subroute에 customer를 추가할 수 있는지 check코드
    vehicle_capacity = 100 # instance['vehicle_capacity']
    depart_due_time = instance['depart_dest']['due_time'] # destination의 due_time까진 도착해야한다
    vehicle_load ,elapsed_time ,arrival_time, last_customer_id = 0,0,0,0
    dist_matrix = instance['distance_matrix']

    # sub_route, customer = [0,1], 3 # For test --> 나중에 이 줄 지워야함

    # sub_route에 대한 용향(vihicle_load), 경과시간(elapsed_time), 도착시간(arrival_time)
    for sub_route_cust in sub_route:
        instance_customer_name = instance_list[sub_route_cust]
        instance_customer_1 = instance[instance_customer_name]
        demand = instance_customer_1['demand']
        origin_idx, destination_idx = instance_customer_1['origin'], instance_customer_1['destination'] if instance_customer_1['destination'] != 99999 else -1 # 0: origin, -1: 종착지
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
    origin_idx, destination_idx = instance_now['origin'], instance_now['destination'] if instance_now['destination'] != 99999 else -1  # 0: origin, -1: 종착지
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
def ind2route(individual, instance, instance_list=[]):
    route, vehicle_capacity, depart_due_time = [], instance['vehicle_capacity'], instance['depart_dest']['due_time']
    # Initialize a sub-route
    sub_route, vehicle_load, arrival_time, elapsed_time, last_customer_id = [], 0, 0, 0, 0
    dist_matrix = instance['distance_matrix']
    idx = 0
    # For test
    # individual = [0,1,2,3]
    while idx < len(individual) : # sub_route로 묶을 customer의 list를 형성하는 과정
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



