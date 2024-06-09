
import os
import io
import random
from csv import DictWriter
# from deap import base, creator, tools
from . import BASE_DIR
from .utils_hj import make_dirs_for_file, exist, load_instance, merge_rules
import heapq
from collections import defaultdict
from . import ind2route_old
from . import new_path_finder
from loguru import logger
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

def check_add_subroute(args, sub_route, instance, customer, instance_list, costs): # [10003, 20004],instance, 30005
    # 현재의 subroute에 customer를 추가할 수 있는지 check코드 --> 현재의 customers 들로 99999 까지 최단경로로 한붓그리기가 가능해야함. 
    # 1. 가장 먼저 갈 수 있는 최초 방문 node 찾기 
    # 1.2. 이후 제약조건 만족하며 방문가능한 node 찾기
    # 1.2.1 이 때, 제약조건을 만족하지 못할 경우 return False // 끝까지 쭉 찾아나가며 성공한다면?-> return True 및 이 때의 경로 return
    # 제약조건 1. 현재 만들어진 경로를 다 통과했을 때 99999 의 due time 을 넘지 않아야한다. 
    # 제약조건 2. node들을 순회하는 동안 veh_cap 을 넘어서면 안된다. 

    vehicle_capacity = instance['vehicle_capacity']
    depart_due_time = instance['depart_dest']['due_time'] # destination의 due_time까진 도착해야한다
    vehicle_load ,elapsed_time ,arrival_time, last_customer_id = 0,0,0,0
    dist_matrix = instance['distance_matrix']

    if 'fixed' in args.instance_name.lower():
        new_path = new_path_finder.new_fixed_path_find(args, sub_route + [customer], instance, instance_list, costs)
    else:
        new_path = new_path_finder.new_path_find(args, sub_route + [customer], instance, instance_list, costs)
    
    #new_path = new_path_finder.new_path_find(args, sub_route + [customer], instance, instance_list, costs)
    if new_path : # [path, total_distance, travel_time_costs, operating_costs, total_costs]
        return True 
    else: 
        return False
    



    
    
    
    
    
    
def ind2route(args, individual, instance, instance_list, costs):
    route, vehicle_capacity, depart_due_time = [], instance['vehicle_capacity'], instance['depart_dest']['due_time']
    # Initialize a sub-route
    sub_route, args.disabled_customer, vehicle_load, arrival_time, elapsed_time, last_customer_id = [], [], 0, 0, 0, 0
    dist_matrix = instance['distance_matrix']
    idx = 0

    # For test
    #individual = [18, 22 ,3]

    while idx < len(individual)  : # sub_route로 묶을 customer의 list를 형성하는 과정
        # if ind2route_old.check_add_subroute(sub_route, instance, individual[idx], instance_list):
        if check_add_subroute(args, sub_route, instance, individual[idx], instance_list, costs):# and vehicle_load < 0.8 * vehicle_capacity:
            sub_route.append(individual[idx])
            vehicle_load += instance[instance_list[individual[idx]]]['demand']
        #route 개수를 n개로 하고 싶으면 n-1 기입
        # elif len(route) < 1:
        #     # sub_route 초기화 초기화 초기화
        #     sub_route1 = []
        #     sub_route2 = []
        #     # sub_route1 = sub_route
        #     # route.append(sub_route1)
        #     # route.append(sub_route)
        #     sub_route2= sub_route
        else:
            #승객 못태우면 넘어가기
            args.disabled_customer.append(individual[idx])
            # Initialize a new sub-route and add to it

        last_customer_id = individual[idx]
        idx+=1

    #if sub_route != []: route.append(sub_route)
    if sub_route != []:
        if vehicle_load >= vehicle_capacity*0.1:
            route.append(sub_route)
        else:
            # TW: 용량이 80만큼 안찼다면, 아까의 disabled_customer를 가져와서 하나씩 채워보는 코드를 작성해놓음
            idx = 0
            while idx < len(args.disabled_customer) :
                if check_add_subroute(args, sub_route, instance, args.disabled_customer[idx], instance_list, costs):
                    sub_route.append(args.disabled_customer[idx])
                idx+=1
            route.append(sub_route)
        

        #while args.disabled_customer != []:
        #while len(args.disabled_customer) > len(individual)* 0.1 :
        while len(route) < 6:
            idx = 0
            sub_route = []
            vehicle_load = 0
            while idx < len(args.disabled_customer) and vehicle_load < vehicle_capacity * 0.9 :
            #while vehicle_load < vehicle_capacity * 0.3:
                if check_add_subroute(args, sub_route, instance, args.disabled_customer[idx], instance_list, costs):
                    sub_route.append(args.disabled_customer[idx])
                    vehicle_load += instance[instance_list[individual[idx]]]['demand']
                    args.disabled_customer.remove(args.disabled_customer[idx])
                else: idx +=1
            route.append(sub_route)

                    #if vehicle_load >= vehicle_capacity * 0.8:
                    #    route.append(sub_route)
                    #else:
                    #    # TW: 용량이 80만큼 안찼다면, 아까의 disabled_customer를 가져와서 하나씩 채워보는 코드를 작성해놓음
                    #    idx = 0
                    #    while idx < len(args.disabled_customer) :
                    #        if check_add_subroute(args, sub_route, instance, args.disabled_customer[idx], instance_list, costs):
                    #            sub_route.append(args.disabled_customer[idx])
                    #            vehicle_load += instance[instance_list[individual[idx]]]['demand']
                    #            args.disabled_customer.remove(args.disabled_customer[idx])
                    #        idx+=1
            #route.append(sub_route)

        # 차량 대수 조정 -> 2대로 하기 위해서
        #if len(route) == 1:
        #    idx = 0
        #    sub_route = []
        #    vehicle_load = 0
        #    while idx < len(args.disabled_customer) :
        #        if check_add_subroute(args, sub_route, instance, args.disabled_customer[idx], instance_list, costs):
        #            sub_route.append(args.disabled_customer[idx])
        #            vehicle_load += instance[instance_list[individual[idx]]]['demand']
        #            args.disabled_customer.remove(args.disabled_customer[idx])
        #        idx +=1
        #    route.append(sub_route)
        ###
        #if len(route) == 2:
        #    idx = 0
        #    sub_route = []
        #    vehicle_load = 0
        #    while idx < len(args.disabled_customer) :
        #        if check_add_subroute(args, sub_route, instance, args.disabled_customer[idx], instance_list, costs):
        #            sub_route.append(args.disabled_customer[idx])
        #            vehicle_load += instance[instance_list[individual[idx]]]['demand']
        #            args.disabled_customer.remove(args.disabled_customer[idx])
        #        idx +=1
        #    route.append(sub_route)
#
        #if len(route) == 3:
        #    idx = 0
        #    sub_route = []
        #    vehicle_load = 0
        #    while idx < len(args.disabled_customer) :
        #        if check_add_subroute(args, sub_route, instance, args.disabled_customer[idx], instance_list, costs):
        #            sub_route.append(args.disabled_customer[idx])
        #            vehicle_load += instance[instance_list[individual[idx]]]['demand']
        #            args.disabled_customer.remove(args.disabled_customer[idx])
        #        idx +=1
        #    route.append(sub_route)

        #if len(route) == 4:
        #    idx = 0
        #    sub_route = []
        #    vehicle_load = 0
        #    while idx < len(args.disabled_customer) :
        #        if check_add_subroute(args, sub_route, instance, args.disabled_customer[idx], instance_list, costs):
        #            sub_route.append(args.disabled_customer[idx])
        #            vehicle_load += instance[instance_list[individual[idx]]]['demand']
        #            args.disabled_customer.remove(args.disabled_customer[idx])
        #        idx +=1
        #    route.append(sub_route)

        #if len(route) == 5:
        #    idx = 0
        #    sub_route = []
        #    vehicle_load = 0
        #    while idx < len(args.disabled_customer) :
        #        if check_add_subroute(args, sub_route, instance, args.disabled_customer[idx], instance_list, costs):
        #            sub_route.append(args.disabled_customer[idx])
        #            vehicle_load += instance[instance_list[individual[idx]]]['demand']
        #            args.disabled_customer.remove(args.disabled_customer[idx])
        #        idx +=1
        #    route.append(sub_route)

        #if len(route) == 6:
        #    idx = 0
        #    sub_route = []
        #    vehicle_load = 0
        #    while idx < len(args.disabled_customer) :
        #        if check_add_subroute(args, sub_route, instance, args.disabled_customer[idx], instance_list, costs):
        #            sub_route.append(args.disabled_customer[idx])
        #            vehicle_load += instance[instance_list[individual[idx]]]['demand']
        #            args.disabled_customer.remove(args.disabled_customer[idx])
        #        idx +=1
        #    route.append(sub_route)
        #
        #if len(route) == 7:
        #    idx = 0
        #    sub_route = []
        #    vehicle_load = 0
        #    while idx < len(args.disabled_customer) :
        #        if check_add_subroute(args, sub_route, instance, args.disabled_customer[idx], instance_list, costs):
        #            sub_route.append(args.disabled_customer[idx])
        #            vehicle_load += instance[instance_list[individual[idx]]]['demand']
        #            args.disabled_customer.remove(args.disabled_customer[idx])
        #        idx +=1
        #    route.append(sub_route)

    return route



