from collections import defaultdict

def new_path_find(sub_route, instance, instance_list, costs):
    # 현재의 sub_route 로 받은 customer 들을 이용한 최단 경로루트 생성 및 cost 계산. 
    unit_cost, init_cost, wait_cost, delay_cost = costs # costs = [unit_cost, init_cost, wait_cost, delay_cost]
    sub_route_cost, sub_route_distance = 0, 0
    route = [0]
    node_origin_dict, node_destination_dict = defaultdict(list), defaultdict(list)
    dist_matrix = instance['distance_matrix']
    node_origins, node_destinations = set(), set()
    node_origins.add(0) # 0번에서 출발하는 코스 default 추가
    # node_destinations.add(-1) # 무조건 마지막 종착지는 -1이어야하므로
    node_distances = defaultdict(dict)
    # TODO FOR TEST
    sub_route = [0,1,3,5,7]
    # TODO END
    for idx, instance_idx in enumerate(sub_route): # 먼저 sub_route 에 존재하는 customer에 대한 origin, destination 처리
        inst = instance_list[instance_idx] # "customer_10003={,,,}", "customer_20004" ,,, 들이 나올예정
        ori, dest = list(map(int, inst.split('_')[-1].split('000')))
        node_origins.add(ori)
        node_destinations.add(dest if dest!=99999 else -1)
        sub_route_distance += instance[instance_list[instance_idx]]['service_time'] # 모든 서비스타임은 한번씩 미리 더해놔줘버림 (뒤에선 service time 고려하지 않음)
        node_origin_dict[ori].append(instance[inst])
        node_destination_dict[dest if dest!=99999 else -1].append(instance[inst])
    
    
    
    all_nodes = node_origins.union(node_destinations)
    # make 각 node에서 모든 node 까지의 distance 미리 만들어놓기 (계산효율성)
    for ori_all_nodes in all_nodes:
        node_distances[ori_all_nodes] = {destination: dist_matrix[ori_all_nodes][destination] for destination in all_nodes} # list(filter(lambda x: x != ori, all_nodes))

    # Greedy shortest whole path algorithm
    # [[[[[[[[[[[[[[[[[먼저 Origin 들에 대한 최단경로 생성]]]]]]]]]]]]]]]]]]]
    # now_node=0 # 초기 출발은 0 에서 시작
    ori_path, ori_distance, ori_time_cost, ori_arrival_time,ori_elapsed_time = greedy_router(node_origin_dict, node_destination_dict, all_nodes, node_distances, costs=costs, destination_distances=dist_matrix[-1], instance=instance)

    # Calculate transport cost (운영비용)
    sub_route_distance = ori_distance + dest_distance
    sub_route_transport_cost = init_cost + unit_cost * sub_route_distance

    # Obtain sub-route cost (통행비용 -- 차량수에따른 추가비용까지 존재함)
    # sub_route_cost = sub_route_time_cost + sub_route_transport_cost (차량 수에 따른 추가 비용)
    sub_route_time_cost = ori_time_cost + dest_time_cost

    # sub_route_cost = sub_route_time_cost + sub_route_transport_cost + len(sub_route) * 10
    # Update total cost
    # sub_route_cost = total_cost + sub_route_cost
    if ori_path[-1] == dest_path[0]:
        final_route = ori_path + dest_path[1:]
    else:
        final_route = ori_path + dest_path
    return final_route, sub_route_distance, sub_route_time_cost, sub_route_transport_cost









def greedy_router(node_origin_dict, node_destination_dict, all_nodes, node_distances, costs, destination_distances , instance): #  승차와 하차 처리까지 해주기
    init_cost, unit_cost, wait_cost, delay_cost = costs
    on_bus_demand = 0  # veh_cap = instance['vehicle_capacity']
    node_now, queue = 0, [0] # queue 는 최종 경로가 될 것임 
    elapsed_time, arrival_time = 0, 0
    sub_route_time_cost, total_distance = 0, 0
    next_node_candidates = set([0] + [i for i in node_origin_dict.keys()])
    
    
    while next_node_candidates or (len(queue) < len(all_nodes) + 1 and queue[-1] != -1) :
        node_now = queue[-1]
        next_node_candidates.remove(node_now) # candidates 에서 last_node 제거
        temp_node_distances = [[v, k] for k, v in node_distances[node_now].items()]

        # next node 로 가능한지 탐색할 node 들 
        temp_node_distances = list(filter(lambda x: (x[1] not in queue) and (x[1] != -1), temp_node_distances))

        if temp_node_distances==[]:
            shortest_next_node_distances, shortest_next_node_number = node_distances[node_now], -1
            node_distances[node_now][-1] = destination_distances[node_now]
            node_distances[-1][-1] = 0
        else:
            shortest_next_node_distances, shortest_next_node_number = sorted(temp_node_distances)[0]
        # next node 로 갈 곳 선정 완료 : shortest_next_node_number 로 갈 것임 


        instance_next = node_origin_dict[shortest_next_node_number]
        # Calculate section distance
        distance = node_distances[node_now][shortest_next_node_number]
        # Update sub-route distance
        total_distance += distance
        arrival_time = elapsed_time + distance
        # next node 도착 완료! , 하차 시작
        on_bus_demand -= node_destination_dict[node_now]['demand'] if node_now != 0 else 0 # 0에서는 내리는 사람도 없음 


        # 만약 1번 node에 도착한 customer가 2개 이상일 경우의 처리를 위한 아래코드임 (동일 origin에 도착한 customer가 2개이상이 아닐경우엔 고민하지 않아도됨)
        for next_instance in instance_next:
            # Calculate time cost
            time_cost = wait_cost * max(next_instance['ready_time'] - arrival_time, 0) + delay_cost * max(arrival_time - next_instance['due_time'], 0)
            # Update sub-route time cost
            sub_route_time_cost += time_cost
            # Update elapsed time
            elapsed_time = arrival_time + next_instance['service_time']
            
            next_node_candidates.add(next_instance['destination'])


        queue.append(shortest_next_node_number)

    # Calculate transport cost
    if isorigin: # origin 집합일 땐, dest 집합의 첫번째꺼 까지의 거리를 더해줘버려야함 .
        sub_route_distance = total_distance
    else:
        sub_route_distance = total_distance + node_distances[queue[-1]][-1]

    # sub_route_transport_cost = init_cost + unit_cost * sub_route_distance

    return queue, sub_route_distance, sub_route_time_cost, arrival_time, elapsed_time
