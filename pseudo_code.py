================================================================================
$$# Algorithm 0: Passenger를 랜덤하게 만들어주는 유전알고리즘
function create_popoulation(last_individual, last_fitnesses):
    if there is no last_individual (first generation) then 
        return randomly_initialized_population
    else 
        mutate(last individual's fitness)
        mate(last individual's fitness)
        choice(last individual's fitness)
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
    route_list = permute(passenger_list)
    feasible_route_list = []
    for each route in route_list do
        if is_feasible(route) then
            feasible_route_list.append(route)
        end if
    end for
    feasible_fitness_route = Min(calculate_cost(feasible_route_list))
    return feasible_fitness_route

$$# Algorithm 3: 주어진 passenger 순서로 태우는 route를 통과하는 bus의 비용을 계산하는 알고리즘

function calculate_cost(route):
    # 여기에 비용 계산 로직 추가
    return cost

$$# Algorithm 4: 주어진 passenger 순서를 bus가 통과할 때, 제약조건을 만족하는지 판단하는 알고리즘

function is_feasible(route):
    # 여기에 제약 검사 로직 추가
    if feasible then 
        return True
    else 
        return False
