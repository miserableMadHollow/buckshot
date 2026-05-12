#include <iostream>
#include <vector>
#include <random>
#include <map>

extern "C" {
    
    struct ProbabilityResult {
        double probability;
        int live_remaining;
        int blank_remaining;
        int total_remaining;
    };
    
    // вероятность боевого выстрела
    double calculate_probability(int live_remaining, int blank_remaining) {
        if (live_remaining + blank_remaining == 0) return 0.0;
        return (double)live_remaining / (live_remaining + blank_remaining) * 100.0;
    }
    
    // вероятность для неизвестных позиций
    double calculate_unknown_probability(int live_remaining, int blank_remaining, int unknown_positions) {
        if (unknown_positions == 0 || (live_remaining + blank_remaining == 0)) return 0.0;
        return (double)live_remaining / (live_remaining + blank_remaining) * 100.0;
    }
    
    // Рекурсивный расчет вероятностей для последовательности
    struct ProbabilityResult* analyze_sequence(int* sequence, int length, int live_total, int blank_total) {
        struct ProbabilityResult* result = new ProbabilityResult();
        
        int lived = 0, blanked = 0;
        for (int i = 0; i < length; i++) {
            if (sequence[i] == 1) lived++;
            else if (sequence[i] == 0) blanked++;
        }
        
        result->live_remaining = live_total - lived;
        result->blank_remaining = blank_total - blanked;
        result->total_remaining = result->live_remaining + result->blank_remaining;
        result->probability = calculate_probability(result->live_remaining, result->blank_remaining);
        
        return result;
    }
    
    // Моделирование одного выстрела (Монте-Карло)
    int simulate_shot(int live_remaining, int blank_remaining) {
        std::random_device rd;
        std::mt19937 gen(rd());
        std::uniform_int_distribution<> dis(0, live_remaining + blank_remaining - 1);
        
        int result = dis(gen);
        return (result < live_remaining) ? 1 : 0; // 1 = live, 0 = blank
    }
    
    // Моделирование серии выстрелов
    int* simulate_shots(int live_remaining, int blank_remaining, int num_shots) {
        int* results = new int[num_shots];
        std::random_device rd;
        std::mt19937 gen(rd());
        
        int current_live = live_remaining;
        int current_blank = blank_remaining;
        
        for (int i = 0; i < num_shots; i++) {
            if (current_live + current_blank == 0) {
                results[i] = -1; // Нет патронов
                break;
            }
            
            std::uniform_int_distribution<> dis(0, current_live + current_blank - 1);
            int shot = dis(gen);
            
            if (shot < current_live) {
                results[i] = 1; // Боевой
                current_live--;
            } else {
                results[i] = 0; // Холостой
                current_blank--;
            }
        }
        
        return results;
    }
    
    // Освобождение памяти
    void free_result(struct ProbabilityResult* result) {
        delete result;
    }
    
    void free_shots(int* results) {
        delete[] results;
    }
}