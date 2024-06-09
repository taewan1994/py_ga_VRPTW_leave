from collections import defaultdict
from itertools import permutations, combinations
from copy import deepcopy
import time
from loguru import logger
import random


def new_fixed_path_find(args, sub_route, instance, instance_list, costs):
    unit_cost, init_cost, wait_cost, delay_cost = costs  # costs = [unit_cost, init_cost, wait_cost, delay_cost]
    sub_route_cost, sub_route_distance = 0, 0
    route = [0]
    node_origin_dict, node_destination_dict = defaultdict(list), defaultdict(list)
    dist_matrix = instance['distance_matrix']
    node_origins, node_destinations = set(), set()
    node_origins.add(0)  # 0번에서 출발하는 코스 default 추가
    node_destinations.add(-1)
    node_destinations_permut = list()
    node_distances = defaultdict(dict)
    total_service_time = 0

    for idx, instance_idx in enumerate(sub_route):  # 먼저 sub_route 에 존재하는 customer에 대한 origin, destination 처리
        inst = instance_list[instance_idx]  # "customer_10003={,,,}", "customer_20004" ,,, 들이 나올예정
        # ori, dest = list(map(int, inst.split('_')[-1].split('0000')))
        # numbers = list(map(int, inst.split('_')[-1]))
        # first_zero_index = numbers.index(0)
        # second_zero_index = numbers.index(0,first_zero_index+1)

        # ori는 첫 번째 '0' 앞의 숫자들로 설정
        ori = int(instance[inst]['origin'])  # int(''.join(map(str, numbers[:first_zero_index])))
        # dest는 두 번째 '0' 뒤의 숫자들로 설정
        dest = int(instance[inst]['destination'])  # int(''.join(map(str, numbers[second_zero_index + 1:])))

        node_origins.add(ori)
        node_destinations.add(dest if dest != 99999 else -1)
        node_destinations_permut.append(dest if dest != 99999 else -1)
        # sub_route_distance += instance[instance_list[instance_idx]]['service_time'] # 모든 서비스타임은 한번씩 미리 더해놔줘버림 (뒤에선 service time 고려하지 않음)
        node_origin_dict[ori].append(instance[inst])
        node_destination_dict[dest if dest != 99999 else -1].append(instance[inst])
        total_service_time += instance[inst]['service_time']
        pass

    all_nodes = node_origins.union(node_destinations)
    # make 각 node에서 모든 node 까지의 distance 미리 만들어놓기 (계산효율성)
    for ori_all_nodes in all_nodes:
        node_distances[ori_all_nodes] = {destination: dist_matrix[ori_all_nodes][destination] for destination in all_nodes}  # list(filter(lambda x: x != ori, all_nodes))

    # Greedy shortest whole path algorithm
    # [[[[[[[[[[[[[[[[[먼저 Origin 들에 대한 최단경로 생성]]]]]]]]]]]]]]]]]]]
    # now_node=0 # 초기 출발은 0 에서 시작
    # node_destinations_permut = list(filter(lambda x: x!= -1, node_destinations_permut)) + [-1]
    # permutation_nodes = list(node_origins) + node_destinations_permut
    all_nodes.discard(0)
    all_nodes.discard(-1)
    filtered_fixed_paths = [tuple(sorted(all_nodes))]
    for i in range(len(filtered_fixed_paths)):
        filtered_fixed_paths[i] = (0,) + filtered_fixed_paths[i] + (-1,)


    each_path_costs = []
    for fixed_path in filtered_fixed_paths:
        each_path_costs.append(fixed_path_traveler(args, fixed_path, node_origin_dict, node_distances, costs, instance, instance_list))
    # each_path_costs = [path, total_distance, travel_time_costs, operating_costs, total_costs]
    # ori_path, ori_distance, ori_time_cost, ori_arrival_time,ori_elapsed_time = pumutation_router(node_origin_dict, node_destination_dict, all_nodes, node_distances, costs=costs, destination_distances=dist_matrix[-1], instance=instance)
    # ori_path, ori_distance, ori_time_cost, ori_arrival_time,ori_elapsed_time = greedy_router(node_origin_dict, node_destination_dict, all_nodes, node_distances, costs=costs, destination_distances=dist_matrix[-1], instance=instance)
    live_paths = list(filter(lambda x: x, each_path_costs))

    #
    if live_paths:
        # sorted_each_path_costs = sorted( live_paths , key=lambda x : x[1])  # Distance 기반 최소
        # sorted_each_path_costs = sorted( live_paths , key=lambda x : x[-1]) # Cost 기반 최소
        sorted_each_path_costs = sorted(live_paths, key=lambda x: x['total_costs'])  # Dic에서 찾아서 쓸 때
        return sorted_each_path_costs[0]  # [path, total_distance, travel_time_costs, operating_costs, total_costs]
    else:
        return False



def new_path_find(args, sub_route, instance, instance_list, costs):
    # 현재의 sub_route 로 받은 customer 들을 이용한 최단 경로루트 생성 및 cost 계산. 
    unit_cost, init_cost, wait_cost, delay_cost = costs # costs = [unit_cost, init_cost, wait_cost, delay_cost]
    sub_route_cost, sub_route_distance = 0, 0
    route = [0]
    node_origin_dict, node_destination_dict = defaultdict(list), defaultdict(list)
    dist_matrix = instance['distance_matrix']
    node_origins, node_destinations = set(), set()
    node_origins.add(0) # 0번에서 출발하는 코스 default 추가
    node_destinations.add(-1)
    node_destinations_permut = list()
    node_distances = defaultdict(dict)
    total_service_time = 0

    # TODO FOR TEST
    #sub_route = [60, 15, 68, 2, 25, 18, 28, 12, 1, 65, 6, 62, 64, 27, 71, 72, 20]

    # TODO END
    for idx, instance_idx in enumerate(sub_route): # 먼저 sub_route 에 존재하는 customer에 대한 origin, destination 처리
        inst = instance_list[instance_idx] # "customer_10003={,,,}", "customer_20004" ,,, 들이 나올예정
        #ori, dest = list(map(int, inst.split('_')[-1].split('0000')))
        # numbers = list(map(int, inst.split('_')[-1]))
        # first_zero_index = numbers.index(0)
        # second_zero_index = numbers.index(0,first_zero_index+1)

        # ori는 첫 번째 '0' 앞의 숫자들로 설정
        ori = int(instance[inst]['origin']) # int(''.join(map(str, numbers[:first_zero_index])))
        # dest는 두 번째 '0' 뒤의 숫자들로 설정
        dest = int(instance[inst]['destination']) # int(''.join(map(str, numbers[second_zero_index + 1:])))

        node_origins.add(ori)
        node_destinations.add(dest if dest!=99999 else -1)
        node_destinations_permut.append(dest if dest!=99999 else -1)
        # sub_route_distance += instance[instance_list[instance_idx]]['service_time'] # 모든 서비스타임은 한번씩 미리 더해놔줘버림 (뒤에선 service time 고려하지 않음)
        node_origin_dict[ori].append(instance[inst])
        node_destination_dict[dest if dest!=99999 else -1].append(instance[inst])
        total_service_time += instance[inst]['service_time']
        pass
    
    
    all_nodes = node_origins.union(node_destinations)
    # make 각 node에서 모든 node 까지의 distance 미리 만들어놓기 (계산효율성)
    for ori_all_nodes in all_nodes:
        node_distances[ori_all_nodes] = {destination: dist_matrix[ori_all_nodes][destination] for destination in all_nodes} # list(filter(lambda x: x != ori, all_nodes))

    # Greedy shortest whole path algorithm
    # [[[[[[[[[[[[[[[[[먼저 Origin 들에 대한 최단경로 생성]]]]]]]]]]]]]]]]]]]
    # now_node=0 # 초기 출발은 0 에서 시작
    # node_destinations_permut = list(filter(lambda x: x!= -1, node_destinations_permut)) + [-1]
    # permutation_nodes = list(node_origins) + node_destinations_permut
    all_nodes.discard(0)
    all_nodes.discard(-1)
    if 1 in all_nodes:
        all_nodes.discard(1)
        permutation_nodes = list(all_nodes)

        if permutation_nodes:
            permuted_nodes=list(permutations(permutation_nodes, len(permutation_nodes)))
            # print(len(permuted_nodes))

            for i in range(len(permuted_nodes)):
                permuted_nodes[i] = (0,1) + permuted_nodes[i] + ( -1,)
        else: permuted_nodes=[(0,1,-1)]
    else:
        permutation_nodes = list(all_nodes)
        permuted_nodes = list(permutations(permutation_nodes, len(permutation_nodes)))
        for i in range(len(permuted_nodes)):
            permuted_nodes[i] = (0,) + permuted_nodes[i] + (-1,)
    filtered_fixed_paths = node_permutation_constraint(args, permuted_nodes, node_origins, node_destinations, node_origin_dict, node_destination_dict)
    #print(len(permuted_nodes))
    del permuted_nodes
    # filtered_fixed_paths = list(set(filter(lambda x: x[0] == 0 and x[1] in node_origins and x[-1] == -1 , permutations(permutation_nodes, len(permutation_nodes)))))
    # node 간 거리를 통한 제약조건 ,

    each_path_costs = []
    for fixed_path in filtered_fixed_paths:
        each_path_costs.append(fixed_path_traveler(args, fixed_path, node_origin_dict, node_distances, costs, instance, instance_list))
    # each_path_costs = [path, total_distance, travel_time_costs, operating_costs, total_costs]
    # ori_path, ori_distance, ori_time_cost, ori_arrival_time,ori_elapsed_time = pumutation_router(node_origin_dict, node_destination_dict, all_nodes, node_distances, costs=costs, destination_distances=dist_matrix[-1], instance=instance)
    # ori_path, ori_distance, ori_time_cost, ori_arrival_time,ori_elapsed_time = greedy_router(node_origin_dict, node_destination_dict, all_nodes, node_distances, costs=costs, destination_distances=dist_matrix[-1], instance=instance)
    live_paths = list(filter(lambda x: x, each_path_costs))

    # 
    if live_paths:
        # sorted_each_path_costs = sorted( live_paths , key=lambda x : x[1])  # Distance 기반 최소
        # sorted_each_path_costs = sorted( live_paths , key=lambda x : x[-1]) # Cost 기반 최소
        sorted_each_path_costs = sorted( live_paths , key=lambda x : x['total_costs']) # Dic에서 찾아서 쓸 때
        return sorted_each_path_costs[0] # [path, total_distance, travel_time_costs, operating_costs, total_costs]
    else:
        return False
    # [path, total_distance, travel_time_costs, operating_costs, total_costs, total_wait_costs, total_detoured_costs, on_bus_demand, mean_detour_ratio]
    # [0      ,  1                 ,2                ,3            , 4               ,5                 ,6                  ,7              ,8         ]

def node_permutation_constraint(args, permuted_nodes, node_origins, node_destinations, node_origin_dict, node_destination_dict):
    # node 간 거리를 통한 제약조건 ,
    # 갔던곳은 다시가지말자 논의 OK
    return_list = []
    kidnap_break = True
    # For Test
    #permuted_nodes = [(0,1,3,4,5,6,9,8,7,9,10,-1)]
    # node_origins = (1,3)
    # node_destinations = (9,10)
    for x in permuted_nodes:
        #For Test
        kidnap_break = True
        if x[0] != 0 : continue # 첫번째는 무조건 버스차고지
        #if x[1] not in node_origins: continue # 차고지에서 나와 처음으로 방문하는 node는 origin중 하나여야함
        if x[-1] != -1 : continue # 마지막은 무조건 지하철
        if 1 in x:
            if x[1] != 1 : continue
        # 이거 해결 못하겠어: (만약 x 안에 9가 있으면 x[-2]=9 여야한다 이렇게 하고싶어)
        # 9, 10 동시에 있는 경우
        in_x_final_dest_nodes = set(x) & set(args.final_destination_list) # x 안에 들어있는 녀석들로만 세팅 변경
        # in_x_final_dest_nodes = list(filter(lambda f_node: f_node in x, set(args.final_destination_list)))
        last_nodes = x[-len(in_x_final_dest_nodes):]
        if set(in_x_final_dest_nodes) != set(last_nodes): continue

        in_x_first_nodes = set(x) & set(args.first_list)
        fist_nodes = x[:len(in_x_first_nodes)]
        if set(in_x_first_nodes) != set(fist_nodes):continue

        # if 9 in x and 10 in x:
        #     if x[-3] != 9 : continue
        # if 9 in x and 10 in x:
        #     if x[-2] != 10 : continue
        # # 9만 있는 경우
        # elif 9 in x and 10 not in x:
        #     if x[-2] != 9: continue
        # # 10만 있는 경우
        # elif 10 in x and 9 not in x:
        #     if x[-2] != 10: continue
        # else: continue
        for idx, i in enumerate(x): # 한번 방문했던곳을 다시 방문하는지 check 하고 거르는 코드 
            now_visited = x[:idx]
            should_visited_nodes = [nnn['origin'] for nnn in node_destination_dict[i]] # destination 에 속하는 녀석들의 origin 모음집
            if list(filter(lambda x: x not in now_visited  , should_visited_nodes)): # 먼저 들렸어야하는 origin 중 should_nodes에 없는게 하나라도 있다면! -> kidnap_break
                 kidnap_break = False # Remove kidnapping
                 break
        if kidnap_break == False:
            continue
        return_list.append(x) # destination 중 origin에 없는것은 중복을 허용해선 안된다.



    return return_list
    # print(return_list)




def fixed_path_traveler(args, path, node_origin_dict,  node_distances, costs, instance, instance_list):
    # 주어진 filtered_fixed_paths 를 그대로 따라가면서 cost, elapsed_time, distances 게산
    unit_cost, init_cost, wait_cost, delay_cost = costs
    elapsed_time, arrival_time = 0, 0
    on_bus_demand = 0
    total_distance = 0
    last_node = 0
    due_time = 0
    fare = 0
    detour_rate = 0
    mean_detour_ratio = 0
    fixed_path_cost=0
    updated_elapsed_time = 0
    total_costs, operating_costs = 0,0
    total_customer = 0
    total_ratio = 0
    node_destination_dict = defaultdict(list)
    args.fixed_bus_passengers = []
    total_wait_costs, total_detoured_costs, total_operation_cost = 0,0,0 # 늦게 service받아서 발생한 cost들, 우회해서 발생한 costs들

    for path_idx, now_node in enumerate(path[1:]):
        total_distance += node_distances[last_node][now_node]
        arrival_time += elapsed_time
        # # random_distance_ratio, random_slow_ratio, random_slow_distance_ratio_1, random_slow_distance_ratio_2


        random_slow_ratio = random.uniform(0, 1)
        if random_slow_ratio > args.random_distance_ratio or args.random_distance_onoff == False: # 정상일때
            slow_ratio = 1
        else: # 랜덤 시작 
            random_slow_dist_ratio = random.uniform(0, 1)
            if random_slow_dist_ratio > args.random_slow_ratio: # 저감 시 90%확률로 속도10%저감 
                slow_ratio = 1 - args.random_slow_distance_ratio_1
            else:                                               # 저감 시 10% 확률로 20% 저감
                slow_ratio = 1 - args.random_slow_distance_ratio_2
        arrival_time += (node_distances[last_node][now_node] * 60 / (args.vehicle_avg_speed * slow_ratio))


        elapsed_time = 0
        sub_mean_detour_ratio = 0
        number_of_customers = 0
        sum_detour_ratio =0
        fixed_path_cost = 0

        elapsed_time1 = 0
        if now_node in node_destination_dict: # 해당 정류장에서 내리겠다는 사람이 있어야 내림
            for now_node_customers in node_destination_dict[now_node]: # 내리기 시작
                # on_bus_demand -= now_node_customers['demand']
                # 내가 direct로 가는것보다 돌아감으로 인해 발생하는 costs

                #total_detoured_costs += now_node_customers['demand'] * delay_cost * max(arrival_time - (elapsed_time + now_node_customers['direct_dest_arrival_time']), 0)

                pick_up = now_node_customers['origin']
                drop_off = now_node_customers['destination']
                travel_time_cost = now_node_customers['demand'] * delay_cost * (total_distance - now_node_customers['pick_up_distance']) * (60/args.vehicle_avg_speed)
                if travel_time_cost + now_node_customers['wait_time_cost'] < now_node_customers['bus_penalty'] * now_node_customers['demand']:
                    total_detoured_costs += travel_time_cost
                else:
                    fixed_path_cost += now_node_customers['bus_penalty'] * now_node_customers['demand']
                    total_wait_costs -= now_node_customers['wait_time_cost']
                    on_bus_demand -= now_node_customers['demand']
                    fare -= args.fare_list * now_node_customers['demand']
                    args.fixed_bus_passengers.append(now_node_customers)
                #total_detoured_costs += now_node_customers['demand'] * delay_cost * (total_distance - now_node_customers['pick_up_distance']) * (60/args.vehicle_avg_speed)
                temp_customer['travel_time_cost'] = now_node_customers['demand'] * delay_cost * (total_distance - now_node_customers['pick_up_distance']) * (60/args.vehicle_avg_speed)
                # direct_distance = node_distances[pick_up][drop_off]
                # detour_distance = total_distance - node_distances[]

                # Detour 적용
                if now_node_customers['direct_distance'] == 0:
                    detour_rate = 0
                else:
                    detour_rate = ((total_distance- now_node_customers['pick_up_distance'])) / now_node_customers['direct_distance']
                if detour_rate > args.detour_rate_threshold:
                    return[]

                sum_detour_ratio += detour_rate
                if now_node_customers['origin'] != 9 and 10:
                    number_of_customers += len(node_destination_dict[now_node])
                else: number_of_customers =0
            if number_of_customers > 0:
                sub_mean_detour_ratio = sum_detour_ratio
            else: sub_mean_detour_ratio, sub_mean_detour_ratio = 0,0
        total_customer +=number_of_customers
        total_ratio +=sub_mean_detour_ratio
        if total_customer != 0:
            mean_detour_ratio = total_ratio / total_customer


        if now_node in node_origin_dict: # 해당 정류장에서 타겠다는 사람이 있어야 태움
            for now_node_customers in node_origin_dict[now_node]: # 태우기 시작
                #due_time = 0
                # 내가 ready 한 시간보다 차량이 늦게와서 발생하는 costs
                #if now_node_customers['ready_time'] * 0.9 > arrival_time:
                #    return []
                #total_wait_costs += now_node_customers['demand'] * wait_cost * max(arrival_time - now_node_customers['ready_time'], 0)
                wait_time_cost = now_node_customers['demand'] * wait_cost * abs(arrival_time - now_node_customers['ready_time'])
                total_wait_costs += wait_time_cost
                elapsed_time1 = 0
                for now_node_customers1 in node_origin_dict[now_node]: # 태우기 시작
                    elapsed_time1 += now_node_customers1['service_time']
                on_bus_demand += now_node_customers['demand']
                elapsed_time = now_node_customers['service_time']
                due_time = arrival_time + elapsed_time1

                fare += args.fare_list * now_node_customers['demand']
                temp_customer = deepcopy(now_node_customers)
                #temp_customer['direct_dest_arrival_time'] = elapsed_time + node_distances[now_node][now_node_customers['destination'] if now_node_customers['destination']!=99999 else -1]

                #temp_customer['direct_dest_arrival_time'] = arrival_time + elapsed_time1
                #temp_customer['direct_dest_arrival_time'] = arrival_time + elapsed_time1 + node_distances[now_node][now_node_customers['destination'] if now_node_customers['destination'] != 99999 else -1]
                if now_node_customers['destination'] != 99999 and now_node_customers['destination'] != 9:
                    temp_customer['direct_dest_arrival_time'] = arrival_time + elapsed_time1+ node_distances[now_node_customers['origin']][now_node_customers['destination']]
                else:
                    temp_customer['direct_dest_arrival_time'] = arrival_time + elapsed_time1+ node_distances[now_node_customers['origin']][-1]

                node_destination_dict[now_node_customers['destination'] if now_node_customers['destination'] != 99999 else -1].append(temp_customer)
                temp_customer['pick_up_distance'] = node_distances[last_node][now_node]
                temp_customer['pick_up_distance'] = total_distance
                temp_customer['wait_time_cost'] = wait_time_cost

                #temp_customer['direct_distance'] =  node_distances[now_node_customers['origin']][now_node_customers['destination'] if now_node_customers['destination'] != 99999 else -1]
                if now_node_customers['destination'] != 99999 and now_node_customers['destination'] != 9:
                    temp_customer['direct_distance'] = node_distances[now_node_customers['origin']][now_node_customers['destination']]
                else:
                    temp_customer['direct_distance'] = node_distances[now_node_customers['origin']][-1]

        # 용량조건 and due_time 조건 and
        # if instance['vehicle_capacity'] < on_bus_demand or node_distances[now_node][-1] + due_time > instance['depart_dest']['due_time'] :

        instance['depart_dest']['due_time'] = 100
        if instance['vehicle_capacity'] > on_bus_demand:
            if node_distances[now_node][-1] + due_time < instance['depart_dest']['due_time'] : last_node = now_node
            else: return []
        else:
            return []


    # total_costs = total_wait_costs + total_detoured_costs # 기다림시간비용 + 우회시간비용
    travel_time_costs = total_wait_costs + total_detoured_costs # 사람 travel cost
    #operating_costs = init_cost + unit_cost * total_distance # 차량 한 대 당 기본 운행 비용 + 거리운행비용
    operating_costs = ( init_cost + unit_cost * total_distance) - fare # 차량 한 대 당 기본 운행 비용 + 거리운행비용
    #operating_costs =  (init_cost + unit_cost * total_distance) - fare  # 차량 한 대 당 기본 운행 비용 + 거리운행비용
    # OD에 따라 변경
    # not_service_costs = max( len(args.disabled_customer) * 1 * (10 * wait_cost + 15 * delay_cost) , 0) # 안탄사람에 대한 비용
    not_service_costs = fixed_path_cost
    if len(args.disabled_customer) == 0 : not_service_costs = fixed_path_cost
    else:
        for not_serviced_cust in args.disabled_customer:
            #not_service_costs += instance[instance_list[not_serviced_cust]]['taxi_penalty'] #+ instance[instance_list[not_serviced_cust]]['due_time']  # HJ: 이 부분의 service_time 과 같은 key값을 너가 만드는 데이터셋에서 바꿔주면 된다!
            not_service_costs += instance[instance_list[not_serviced_cust]]['bus_penalty']
    
    total_costs = (travel_time_costs + operating_costs  + not_service_costs) # 찐막 cost
    #total_costs = (travel_time_costs + operating_costs)
    #if total_costs ==0 : print(path, now_node)

    return_dic = {
        'path': path, 'total_distance': total_distance, 'travel_time_costs':travel_time_costs, 'operating_costs':operating_costs, 'total_costs':total_costs,
        'total_wait_costs':total_wait_costs, 'total_detoured_costs':total_detoured_costs, 'on_bus_demand':on_bus_demand, 'mean_detour_ratio':mean_detour_ratio, 'not_service_costs':not_service_costs, 'fixed_bus_passengers': args.fixed_bus_passengers, 'disabled_customer': args.disabled_customer,
    }
    return return_dic
    # return [path, total_distance, travel_time_costs, operating_costs, total_costs, total_wait_costs, total_detoured_costs, on_bus_demand, mean_detour_ratio] 




#def greedy_router(node_origin_dict, node_destination_dict, all_nodes, node_distances, costs, destination_distances , instance): #  승차와 하차 처리까지 해주기
#    init_cost, unit_cost, wait_cost, delay_cost = costs
#    on_bus_demand = 0  # veh_cap = instance['vehicle_capacity']
#    node_now, queue = 0, [0] # queue 는 최종 경로가 될 것임
#    elapsed_time, arrival_time = 0, 0
#    sub_route_time_cost, total_distance = 0, 0
#    next_node_candidates = set([0] + [i for i in node_origin_dict.keys()])
#
#
#    while next_node_candidates or (len(queue) < len(all_nodes) + 1 and queue[-1] != -1) :
#        node_now = queue[-1]
#        next_node_candidates.remove(node_now) # candidates 에서 last_node 제거
#        temp_node_distances = [[v, k] for k, v in node_distances[node_now].items()]
#
#        # next node 로 가능한지 탐색할 node 들
#        temp_node_distances = list(filter(lambda x: (x[1] not in queue) and (x[1] != -1), temp_node_distances))
#
#        if temp_node_distances==[]:
#            shortest_next_node_distances, shortest_next_node_number = node_distances[node_now], -1
#            node_distances[node_now][-1] = destination_distances[node_now]
#            node_distances[-1][-1] = 0
#        else:
#            shortest_next_node_distances, shortest_next_node_number = sorted(temp_node_distances)[0]
#        # next node 로 갈 곳 선정 완료 : shortest_next_node_number 로 갈 것임
#
#
#        instance_next = node_origin_dict[shortest_next_node_number]
#        # Calculate section distance
#        distance = node_distances[node_now][shortest_next_node_number]
#        # Update sub-route distance
#        total_distance += distance
#        arrival_time = elapsed_time + distance
#        # next node 도착 완료! , 하차 시작
#        on_bus_demand -= node_destination_dict[node_now]['demand'] if node_now in node_destination_dict else 0 # 0에서는 내리는 사람도 없음
#
#
#        # 만약 1번 node에 도착한 customer가 2개 이상일 경우의 처리를 위한 아래코드임 (동일 origin에 도착한 customer가 2개이상이 아닐경우엔 고민하지 않아도됨)
#        for next_instance in instance_next:
#            # Calculate time cost
#            time_cost = wait_cost * max(next_instance['ready_time'] - arrival_time, 0) + delay_cost * max(arrival_time - next_instance['due_time'], 0)
#            # Update sub-route time cost
#            sub_route_time_cost += time_cost
#            # Update elapsed time
#            elapsed_time = arrival_time + next_instance['service_time']
#
#            on_bus_demand += next_instance['demand']
#            next_node_candidates.add(next_instance['destination'])
#
#
#        queue.append(shortest_next_node_number)
#
#    # Calculate transport cost
#    if isorigin: # origin 집합일 땐, dest 집합의 첫번째꺼 까지의 거리를 더해줘버려야함 .
#        sub_route_distance = total_distance
#    else:
#        sub_route_distance = total_distance + node_distances[queue[-1]][-1]
#
#    # sub_route_transport_cost = init_cost + unit_cost * sub_route_distance
#
#    return queue, sub_route_distance, sub_route_time_cost, arrival_time, elapsed_time
