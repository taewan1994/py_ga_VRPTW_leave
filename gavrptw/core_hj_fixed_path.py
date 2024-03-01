# -*- coding: utf-8 -*-

import os
import io
import random
from csv import DictWriter
# from deap import base, creator, tools
from . import BASE_DIR
from .utils_hj import make_dirs_for_file, exist, load_instance, merge_rules
from .ind2route_code import ind2route, get_fixed_route_result
from .sub_route_minimum_cost import sub_route_to_minimum_cost_path
from collections import defaultdict
from .new_path_finder import fixed_path_traveler

def run_vrptw_fixed(instance_name, unit_cost, init_cost, wait_cost, delay_cost, ind_size, pop_size, cx_pb, mut_pb, n_gen, export_csv=False, customize_data=False):
    '''gavrptw.core.run_gavrptw(instance_name, unit_cost, init_cost, wait_cost, delay_cost, ind_size, pop_size, cx_pb, mut_pb, n_gen, export_csv=False, customize_data=False)'''
    if customize_data: json_data_dir = os.path.join(BASE_DIR, 'data', 'json_customize')
    else: json_data_dir = os.path.join(BASE_DIR, 'data', 'json')

    json_file = os.path.join(json_data_dir, f'{instance_name}.json')
    instance = load_instance(json_file=json_file)
    if instance is None: return
    dist_matrix = instance['distance_matrix']
    costs = [unit_cost, init_cost, wait_cost, delay_cost]
    instance_list = list(filter(lambda x: 'customer' in x, [k for k in instance]))
    for key in instance_list:
        instance[key]['origin'] = int(key.split('_')[1].split('000')[0])
    print("Instance 처리완료")
    node_origins, node_destinations = set(), set()
    node_origin_dict = defaultdict(list)
    node_origins.add(0)  # 0번에서 출발하는 코스 default 추가
    # node_destinations.add(-1) # 무조건 마지막 종착지는 -1이어야하므로
    node_distances = defaultdict(dict)
    node_off_dic = defaultdict(int) # 각 node별 하차할 인원이 기록된 dict
    for idx, instance_idx in enumerate(instance_list):  # 먼저 sub_route 에 존재하는 customer에 대한 origin, destination 처리
        inst = instance[instance_idx]  # "customer_10003={,,,}", "customer_20004" ,,, 들이 나올예정
        ori, dest = list(map(int, instance_idx.split('_')[-1].split('000')))
        node_origins.add(ori)
        node_destinations.add(dest if dest != 99999 else -1)
        node_origin_dict[ori].append(inst)
    all_nodes = node_origins.union(node_destinations)

    # make 각 node에서 모든 node 까지의 distance 미리 만들어놓기 (계산효율성)
    for ori_all_nodes in all_nodes:
        node_distances[ori_all_nodes] = {destination: dist_matrix[ori_all_nodes][destination] for destination in all_nodes}  # list(filter(lambda x: x != ori, all_nodes))

    #fixed path 돌리기 위한 부분
    total_costs, total_distances, operating_costs, travel_time_costs = 0, 0, 0, 0
    raw_fixed_path = instance['fixed_route']
    fixed_path_list = []
    temp_fixed_path = []
    if instance['fixed_route'][-1] != -1 : instance['fixed_route'].append(-1)
    for idxx, fixed_node in enumerate(raw_fixed_path):
        temp_fixed_path.append(fixed_node)
        traveler_output = fixed_path_traveler(temp_fixed_path, node_origin_dict, node_distances, costs, instance)
        if traveler_output :
            path, route_distance, route_travel_time_costs, route_operating_costs, route_costs = traveler_output
            total_distances += route_distance
            travel_time_costs += route_travel_time_costs
            operating_costs += route_operating_costs
            total_costs += route_costs
            print(f"Sub_Route_: {raw_fixed_path[:idxx]} 까지 진행 , Cost: {route_costs}")
            print(f"Sub_Path_: {' -> '.join(list(map(str, path)))}")
            print(f"Total_Cost: {total_costs}, if 0 mean 아직 generation이 제대로 뻗어나가지못해 나온 path가 없는듯함.. ")

        else:
            fixed_path_list.append(temp_fixed_path)
            temp_fixed_path = [fixed_node, ]
        # 일단 아직은 좀더 처리 필요한 코드 상태



    # total_cost, arrival_time, elapsed_time = 0, 0, 0
    # dist_matrix = instance['distance_matrix']
    # fixed_final_route, fixed_route_distance, fixed_route_time_cost, fixed_route_transport_cost = [0, ], 0, 0, 0
    # time_costs = []
    # last_customer_id = 0
    # total_demand, updated_vehicle_load, 재차인원list = 0, 0, []
    # for node_idx in instance['fixed_route']: # Fixed Bus 시작
    #     재차인원list.append(updated_vehicle_load)
    #     역간거리 = dist_matrix[last_customer_id][node_idx]
    #     fixed_route_distance += 역간거리
    #     updated_arrival_time = arrival_time + 역간거리
    #     fixed_final_route.append(node_idx)
    #     # 하차 , 하차시 내리는 시간 (service time)은 고려하지 않음 (승차에서 같이 더해준셈 침)
    #     if node_idx in node_off_dic:
    #         updated_vehicle_load -= node_off_dic[node_idx]
    #     # 승차
    #     elapsed_time = updated_arrival_time
    #     for idx_origin, instance_same_origin in enumerate(node_origin_dict[node_idx]):
    #         origin_idx, destination_idx = instance_same_origin['origin'], instance_same_origin['destination'] if instance_same_origin['destination'] != 99999 else -1  # 0: origin, -1: 종착지
    #         node_off_dic[destination_idx] += instance_same_origin['demand']
    #         demand, service_time = instance_same_origin['demand'], instance_same_origin['service_time']
    #         total_demand += demand
    #         updated_vehicle_load += demand
    #         elapsed_time += service_time # elapsed_time에는 service_time이 다 더해짐
    #         # return_time = dist_matrix[destination_idx][-1]
    #
    #         time_costs.append(wait_cost * max(instance_same_origin['ready_time'] - elapsed_time, 0) + delay_cost * max(elapsed_time - instance_same_origin['due_time'], 0))
    #
    #     arrival_time = elapsed_time
    #     last_customer_id = node_idx


    print(f"FIXED_Route and Distance: {fixed_final_route}, Distances: {fixed_route_distance:.3f}")
    print(f"FIXED_Path_: {' -> '.join(list(map(str, fixed_final_route)))}")
    fixed_transport_cost = init_cost + unit_cost * fixed_route_distance
    total_cost = sum(time_costs) + fixed_transport_cost
    평균재차인원 =  sum(재차인원list) / (len(재차인원list)-1)
    print(f"FIXED_평균재차인원: {평균재차인원:.3f} 명/정거장")
    print(f"FIXED_Transport_Cost: {fixed_transport_cost:.3f}")
    print(f"FIXED_Total_Cost: {total_cost:.3f}")


