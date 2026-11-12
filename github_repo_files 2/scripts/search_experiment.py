"""Compare four search methods on twenty solvable 8 puzzle examples."""

import heapq
import random
from collections import deque

GOAL = (1, 2, 3, 4, 5, 6, 7, 8, 0)


def neighbours(state):
    blank = state.index(0)
    row = blank // 3
    column = blank % 3
    result = []

    moves = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    for row_change, column_change in moves:
        new_row = row + row_change
        new_column = column + column_change

        if 0 <= new_row < 3 and 0 <= new_column < 3:
            other = new_row * 3 + new_column
            board = list(state)
            board[blank], board[other] = board[other], board[blank]
            result.append(tuple(board))

    return result


def manhattan_distance(state):
    distance = 0
    for position, tile in enumerate(state):
        if tile != 0:
            goal_position = tile - 1
            row = position // 3
            column = position % 3
            goal_row = goal_position // 3
            goal_column = goal_position % 3
            distance += abs(row - goal_row) + abs(column - goal_column)
    return distance


def path_length(parents, state):
    length = 0
    while parents[state] is not None:
        state = parents[state]
        length += 1
    return length


def breadth_first_search(start):
    queue = deque([start])
    parents = {start: None}
    expanded = 0

    while queue:
        state = queue.popleft()
        expanded += 1
        if state == GOAL:
            return path_length(parents, state), expanded

        for next_state in neighbours(state):
            if next_state not in parents:
                parents[next_state] = state
                queue.append(next_state)

    return None, expanded


def depth_first_search(start, node_limit=50000):
    stack = [start]
    parents = {start: None}
    expanded = 0

    while stack and expanded < node_limit:
        state = stack.pop()
        expanded += 1
        if state == GOAL:
            return path_length(parents, state), expanded

        for next_state in neighbours(state):
            if next_state not in parents:
                parents[next_state] = state
                stack.append(next_state)

    return None, expanded


def a_star_search(start):
    frontier = [(manhattan_distance(start), 0, 0, start)]
    parents = {start: None}
    best_cost = {start: 0}
    expanded = 0
    order = 0

    while frontier:
        estimate, cost, unused_order, state = heapq.heappop(frontier)
        if cost != best_cost[state]:
            continue

        expanded += 1
        if state == GOAL:
            return path_length(parents, state), expanded

        for next_state in neighbours(state):
            new_cost = cost + 1
            if new_cost < best_cost.get(next_state, 999999):
                best_cost[next_state] = new_cost
                parents[next_state] = state
                order += 1
                priority = new_cost + manhattan_distance(next_state)
                heapq.heappush(frontier, (priority, new_cost, order, next_state))

    return None, expanded


def greedy_best_first_search(start):
    frontier = [(manhattan_distance(start), 0, start)]
    parents = {start: None}
    visited = {start}
    expanded = 0
    order = 0

    while frontier:
        estimate, unused_order, state = heapq.heappop(frontier)
        expanded += 1
        if state == GOAL:
            return path_length(parents, state), expanded

        for next_state in neighbours(state):
            if next_state not in visited:
                visited.add(next_state)
                parents[next_state] = state
                order += 1
                heapq.heappush(frontier, (manhattan_distance(next_state), order, next_state))

    return None, expanded


def make_start_states(number=20, seed=7, scramble_moves=15):
    rng = random.Random(seed)
    states = []

    while len(states) < number:
        state = GOAL
        previous = None
        for move in range(scramble_moves):
            options = []
            for next_state in neighbours(state):
                if next_state != previous:
                    options.append(next_state)
            previous = state
            state = rng.choice(options)

        if state not in states and state != GOAL:
            states.append(state)

    return states


def run_experiment():
    states = make_start_states()
    totals = {"bfs": 0, "dfs": 0, "astar": 0, "greedy": 0}
    solved = {"bfs": 0, "dfs": 0, "astar": 0, "greedy": 0}
    optimal = {"bfs": 0, "dfs": 0, "astar": 0, "greedy": 0}
    path_totals = {"bfs": 0, "dfs": 0, "astar": 0, "greedy": 0}

    print("8-puzzle search experiment")
    print("Twenty solvable starting states, generated with a fixed random seed and 15 legal scramble moves.")
    print("The Manhattan distance is used by A* and greedy best-first search.")
    print("")

    for number, state in enumerate(states, 1):
        bfs_length, bfs_nodes = breadth_first_search(state)
        dfs_length, dfs_nodes = depth_first_search(state)
        astar_length, astar_nodes = a_star_search(state)
        greedy_length, greedy_nodes = greedy_best_first_search(state)

        optimal_length = bfs_length
        results = [
            ("bfs", bfs_length, bfs_nodes),
            ("dfs", dfs_length, dfs_nodes),
            ("astar", astar_length, astar_nodes),
            ("greedy", greedy_length, greedy_nodes),
        ]

        print("Case " + str(number) + " | optimal length " + str(optimal_length))
        for name, length, nodes in results:
            totals[name] += nodes
            if length is not None:
                solved[name] += 1
                path_totals[name] += length
                if length == optimal_length:
                    optimal[name] += 1
            print("  " + name.upper() + ": path=" + str(length) + ", expanded=" + str(nodes))

    print("")
    print("Summary")
    for name in ["bfs", "dfs", "astar", "greedy"]:
        mean_nodes = totals[name] / len(states)
        if solved[name]:
            mean_path = path_totals[name] / solved[name]
        else:
            mean_path = 0
        print(
            name.upper() + ": mean expanded=" + str(round(mean_nodes, 1)) +
            ", solved=" + str(solved[name]) + "/" + str(len(states)) +
            ", optimal=" + str(optimal[name]) + "/" + str(len(states)) +
            ", mean path=" + str(round(mean_path, 1))
        )


if __name__ == "__main__":
    run_experiment()
