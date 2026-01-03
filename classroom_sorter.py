import streamlit as st
import random
from ortools.sat.python import cp_model
import pandas as pd

# --- SOLVER LOGIC (Unchanged from your script) ---
def solve_classroom_assignment(students, num_classrooms, constraints):
    """
    Solves the assignment problem using a 'Waterfall' approach for balance.
    """
    
    # Helper to build and solve the model for a specific target difference
    def attempt_solve(target_diff_limit=None):
        model = cp_model.CpModel()
        x = {}

        # 1. Assignments: Each student in exactly one class
        for s_name in students:
            for c in range(num_classrooms):
                x[(s_name, c)] = model.NewBoolVar(f'{s_name}_in_{c}')
            model.Add(sum(x[(s_name, c)] for c in range(num_classrooms)) == 1)

        # 2. Calculate Class Sizes
        class_sizes = []
        for c in range(num_classrooms):
            size = model.NewIntVar(0, len(students), f'size_{c}')
            model.Add(size == sum(x[(s, c)] for s in students))
            class_sizes.append(size)

        min_size = model.NewIntVar(0, len(students), 'min_size')
        max_size = model.NewIntVar(0, len(students), 'max_size')
        model.AddMinEquality(min_size, class_sizes)
        model.AddMaxEquality(max_size, class_sizes)

        # 3. Handle Balance Strategy
        diff = model.NewIntVar(0, len(students), 'diff')
        model.Add(diff == max_size - min_size)

        if target_diff_limit is not None:
            model.Add(diff <= target_diff_limit)
        
        # 4. User Constraints
        base_weight_scale = len(students) + 10 
        total_constraints = len(constraints)
        constraint_results_map = {} 
        satisfaction_vars = []

        for i, const in enumerate(constraints):
            is_satisfied = model.NewBoolVar(f'constraint_{i}_satisfied')
            
            weight = ((total_constraints - i) * 10) * base_weight_scale
            satisfaction_vars.append(is_satisfied * weight)
            constraint_results_map[i] = is_satisfied

            c_type = const['type']
            args = const['args']

            if c_type == "Separate":
                s1, s2 = args[0], args[1]
                if s1 in students and s2 in students:
                    for c in range(num_classrooms):
                        model.AddBoolOr([x[(s1, c)].Not(), x[(s2, c)].Not(), is_satisfied.Not()])
                else:
                    model.Add(is_satisfied == 1) 

            elif c_type == "Together":
                s1, s2 = args[0], args[1]
                if s1 in students and s2 in students:
                    for c in range(num_classrooms):
                         model.Add(x[(s1, c)] == x[(s2, c)]).OnlyEnforceIf(is_satisfied)
                else:
                    model.Add(is_satisfied == 1)

            elif c_type == "Assign to Room":
                s1, room_idx = args[0], int(args[1]) - 1
                if s1 in students and 0 <= room_idx < num_classrooms:
                    model.Add(x[(s1, room_idx)] == 1).OnlyEnforceIf(is_satisfied)
                else:
                     model.Add(is_satisfied == 0)

        # 5. Objective Function
        if target_diff_limit is not None:
            model.Maximize(sum(satisfaction_vars))
        else:
            model.Maximize(sum(satisfaction_vars) - diff)

        # 6. Solve
        solver = cp_model.CpSolver()
        solver.parameters.random_seed = random.randint(0, 100000)
        status = solver.Solve(model)

        return status, solver, x, constraint_results_map, diff

    # --- MAIN SOLVER LOOP ---
    for limit in [1, 2, 3, 4]:
        status, solver, x, c_map, diff_var = attempt_solve(limit)
        if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            break
    else:
        status, solver, x, c_map, diff_var = attempt_solve(None)

    # --- FORMAT RESULTS ---
    results = {
        "status": status,
        "assignments": {},
        "constraint_status": [],
        "final_diff": 0,
        "mode_used": "Strict" if status in (cp_model.OPTIMAL, cp_model.FEASIBLE) else "Fallback"
    }

    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        results["final_diff"] = int(solver.Value(diff_var))
        for s in students:
            for c in range(num_classrooms):
                if solver.Value(x[(s, c)]):
                    results["assignments"][s] = c + 1
        
        for i in range(len(constraints)):
            met = solver.Value(c_map[i]) == 1
            results["constraint_status"].append(met)
            
    return results

# --- STREAMLIT UI ---

st.set_page_config(page_title="Classroom Sorter", layout="wide")

# Initialize Session State
if "constraints" not in st.session_state:
    st.session_state.constraints = []
if "results" not in st.session_state:
    st.session_state.results = None

# Title
st.title("🏫 Classroom Sorter")
st.markdown("Assign students to classrooms while balancing sizes and satisfying rules.")

# Create two columns for layout
col_left, col_right = st.columns([1, 1.5])

with col_left:
    st.header("1. Setup")
    
    # -- Inputs --
    num_classes = st.number_input("Number of Classrooms", min_value=1, value=3)
    
    raw_students = st.text_area("Student List (One per line)", height=150, placeholder="Alice\nBob\nCharlie\nDavid")
    
    # Parse students immediately for dropdowns
    student_list = [s.strip() for s in raw_students.split('\n') if s.strip()]
    
    st.divider()
    st.header("2. Rules")

    # -- Add Constraint Form --
    
    # 1. MOVE THIS OUTSIDE THE FORM
    # This triggers a rerun immediately when changed, updating the inputs below.
    c_type = st.selectbox("Rule Type", ["Separate", "Together", "Assign to Room"])

    # 2. Start the form for the remaining inputs
    with st.form("add_constraint_form", clear_on_submit=True):
        
        # Dynamic inputs based on the selection above
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            student_a = st.selectbox("Student A", options=[""] + student_list)
        with col_c2:
            if c_type == "Assign to Room":
                # For room assignment, show a number input
                room_target = st.number_input("Room #", min_value=1, max_value=num_classes, step=1)
                student_b = str(room_target) # Store as string to match logic
            else:
                student_b = st.selectbox("Student B", options=[""] + student_list)

        submitted = st.form_submit_button("Add Rule")
        
        if submitted:
            if not student_a:
                st.error("Please select a student.")
            elif c_type != "Assign to Room" and not student_b:
                st.error("Please select a second student.")
            elif c_type != "Assign to Room" and student_a == student_b:
                st.error("Students must be different.")
            else:
                st.session_state.constraints.append({
                    "type": c_type, 
                    "args": [student_a, student_b]
                })
                st.success("Rule added!")

    # -- List Constraints --
    if st.session_state.constraints:
        st.write("### Active Rules (in order of priority)")
        
        # We iterate through the list to display them
        for i, c in enumerate(st.session_state.constraints):
            # Create columns: Text, Up, Down, Delete
            col_txt, col_up, col_down, col_del = st.columns([3, 0.5, 0.5, 0.5])
            
            with col_txt:
                # Display the rule description
                if c["type"] == "Separate":
                    st.write(f"**{i+1}.** ↔️ Separate: {c['args'][0]} & {c['args'][1]}")
                elif c["type"] == "Together":
                    st.write(f"**{i+1}.** 🔗 Together: {c['args'][0]} & {c['args'][1]}")
                elif c["type"] == "Assign to Room":
                    st.write(f"**{i+1}.** 📌 Assign: {c['args'][0]} → Room {c['args'][1]}")

            # MOVE UP BUTTON
            with col_up:
                # Disable 'Up' if it's already at the top (index 0)
                if st.button("⬆️", key=f"up_{i}", disabled=(i == 0)):
                    # Swap current item with the one above it
                    st.session_state.constraints[i], st.session_state.constraints[i-1] = \
                    st.session_state.constraints[i-1], st.session_state.constraints[i]
                    st.rerun()

            # MOVE DOWN BUTTON
            with col_down:
                # Disable 'Down' if it's already at the bottom
                if st.button("⬇️", key=f"down_{i}", disabled=(i == len(st.session_state.constraints) - 1)):
                    # Swap current item with the one below it
                    st.session_state.constraints[i], st.session_state.constraints[i+1] = \
                    st.session_state.constraints[i+1], st.session_state.constraints[i]
                    st.rerun()

            # DELETE BUTTON
            with col_del:
                if st.button("🗑️", key=f"del_{i}"):
                    st.session_state.constraints.pop(i)
                    st.rerun()

    st.divider()
    
    if st.button("✨ Generate Assignments", type="primary", use_container_width=True):
        if not student_list:
            st.error("Please add students first.")
        else:
            with st.spinner("Solving..."):
                result = solve_classroom_assignment(student_list, num_classes, st.session_state.constraints)
                st.session_state.results = result

with col_right:
    st.header("Results")
    
    result = st.session_state.results
    
    if result:
        if result["status"] not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            st.error("❌ No Solution Found. Try reducing constraints.")
        else:
            # Stats
            met_count = sum(result["constraint_status"])
            total_rules = len(st.session_state.constraints)
            diff = result["final_diff"]
            
            # KPI Metrics
            st.metric("Rules Satisfied", f"{met_count}/{total_rules}")      

            # Constraint Breakdown
            if total_rules > 0:
                with st.expander("Rule Satisfaction Details"):
                    for i, met in enumerate(result["constraint_status"]):
                        c = st.session_state.constraints[i]
                        icon = "✅" if met else "❌"
                        st.write(f"{icon} {c['type']} {c['args']}")

            st.divider()

            # Display Classes
            assignments = result["assignments"]
            
            # Group by room
            rooms = {i: [] for i in range(1, num_classes + 1)}
            for s, r in assignments.items():
                rooms[r].append(s)
            
            # Display as columns
            cols = st.columns(num_classes)
            for i, room_num in enumerate(rooms):
                with cols[i]:
                    st.success(f"**Room {room_num}** ({len(rooms[room_num])})")
                    for student in sorted(rooms[room_num]):
                        st.write(f"• {student}")
                
            # Download Button
            # Convert to CSV for download
            df = pd.DataFrame(list(assignments.items()), columns=["Student", "Room"])
            csv = df.to_csv(index=False).encode('utf-8')
            
            st.download_button(
                "📥 Download CSV",
                csv,
                "class_assignments.csv",
                "text/csv",
                key='download-csv'
            )

    else:
        st.info("Enter data on the left and click 'Generate Assignments'.")