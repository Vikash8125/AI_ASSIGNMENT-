# AI Assignment – Helicopter Food-Delivery Optimization

## Project Overview

This project solves a helicopter-based food and relief supply distribution problem using Artificial Intelligence search techniques.

The objective is to distribute dry food, wet food and other essential supplies to flood-affected villages using a fleet of helicopters while maximizing the total objective score and satisfying all operational constraints.

The program considers helicopter capacity, delivery distance, village demands and transportation costs to generate an efficient delivery plan.

## Algorithm Used

The project implements a combination of **Greedy Search and Local Search (Simulated Annealing)**.

### 1. Greedy Initial Solution
- Generates an initial valid delivery plan.
- Selects profitable villages based on marginal profit per additional distance.
- Prioritizes packet types based on value per unit weight.
- Considers helicopter weight and distance limitations.

### 2. Simulated Annealing
Simulated Annealing improves the initial solution by exploring different delivery plans.

The following neighbourhood operations are implemented:

- **Add Trip:** Adds a new delivery trip.
- **Remove Trip:** Removes an existing trip.
- **Merge Trips:** Combines two trips assigned to the same helicopter.
- **Reorder Route:** Changes the order of village visits.
- **Reassign Helicopter:** Assigns a trip to another helicopter.

The algorithm evaluates candidate solutions and accepts improvements while occasionally accepting worse solutions to explore different possibilities.

## Technologies Used

- Programming Language: Python 3
- Algorithm: Greedy Search and Simulated Annealing
- Libraries: Python Standard Library
  - argparse
  - copy
  - math
  - random
  - sys
  - time
  - dataclasses

No external Python libraries are required.

## Project Structure

```text
AI-Assignment/
│
├── AI_assignment 
├── input.txt
├── output.txt
├── README.md
└── writeup.txt
```

## Requirements

- Python 3 installed on your system.
- Linux, Windows or macOS terminal.
- Input file following the assignment input format.

## How to Run

### Step 1: Open the project folder

Open the project folder in VS Code or a terminal.

### Step 2: Execute the program

```bash
python3 AI_assignment input.txt output.txt
```

On Windows, you can also use:

```bash
python AI_assignment input.txt output.txt
```

### Step 3: Check the output

The program generates the delivery plan in the specified output file.

It also displays:
- Execution time
- Number of iterations
- Best valid objective score

## Constraints Considered

The program checks the following constraints:

1. Every helicopter starts and ends its trip at its assigned home city.
2. Total package weight must not exceed helicopter capacity.
3. Each trip must remain within the helicopter's distance capacity.
4. Total distance travelled by each helicopter must not exceed the maximum allowed distance.
5. A helicopter cannot deliver more packets than it carries.
6. Village delivery quantities must not exceed the demand limits for credited meals and other supplies.

## Objective Function

The objective is to maximize:

**Total Objective Score = Total Delivery Value − Total Transportation Cost**

Where:

- Delivery value depends on the quantity and type of supplies delivered.
- Transportation cost includes fixed trip cost and distance-based fuel cost.

## Conclusion

This project demonstrates how Artificial Intelligence search techniques can be applied to a real-world logistics optimization problem.

By combining a Greedy initial solution with Simulated Annealing, the program attempts to generate efficient and valid helicopter delivery plans while maximizing the overall objective score.
