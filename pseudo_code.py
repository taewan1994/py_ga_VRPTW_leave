================================================================================
$$# Algorithm 0: 유전 연산을 통해 해 개선을 진행하는 유전 알고리즘
function create_popoulation(last_population, last_fitnesses):
    if there is no last_population (first generation) then
        return initialized_population(population_size, individual_length)
    else 
        mutate(last population, last_fitness)
        mate(last population, last_fitness)
        select(last population, last_fitness)
        return population

### Algorithm 0 은 유전알고리즘이랑, 우리꺼 파이썬 코드 찾아보면서 좀 맞춰야함 -> TW

$$# Algorithm 1: 해당 population 에서 최적의 route를 찾는 알고리즘 
function GeneticAlgorithm(generations):
    best_route = null
    for each generation_count in range(Predefined Generation Count) do 
        population = create_popoulation()
        for each individual in population do
            call Algorithm2(individual)
            # 최적 해 업데이트
            if best_route is null or individual's best_route < best_route then
                best_route = individual's best_route
            end if
        end for
    end for
    return best_route

$$# Algorithm 2: 주어진 passenger list(승객)을 태우는 vehicle의 최적 route를 찾는 알고리즘

function Algorithm2(passenger_list):
    route_list = permute(passenger_list(node))
    feasible_route_list = []
    for each route in route_list do
        if Algorithm4(route) then
            feasible_route_list.append(route)
        end if
    end for
    feasible_fitness_route = Min(Algorithm3(route))
    return feasible_fitness_route

$$# Algorithm 3: 주어진 passenger 순서로 태우는 route를 통과하는 bus의 비용을 계산하는 알고리즘

function Algorithm3(route):
    # 여기에 비용 계산 로직 추가
    for each passenger in passenger_list:
        Total_Wait_time_cost = (Bus_arrival_time - Passenger_ready_time) * wait_time_cost
        Total_Travel_time_cost = Passenger_travel_distance * Travel_time_cost
    Total_Operation_cost = Total_distance * operation_cost
    Total_fare = len(passenger_list) * fare
    Total_not_Serverd_cost = (Total_Number_of_passengers - len(passenger_list)) * not_served_cost
    Total_cost = Total_wall_cost + Total_Travel_time_cost + Total_Operation_cost - Total_fare - Total_not_Serverd_cost

    return Total_cost

$$# Algorithm 4: 주어진 passenger 순서를 bus가 통과할 때, 제약조건을 만족하는지 판단하는 알고리즘

function Algorithm4(route):
    # 여기에 제약 검사 로직 추가
    On_demand_passenger < Capacity
    Detour_ratio < Max_detour_ratio
    travel_time < Max_travel_time
    Passenger_ready_time < Bus_arrival_time
    # Kidnap 부분을 어떻게 쓰지?!
    if feasible then 
        return True
    else 
        return False
