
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