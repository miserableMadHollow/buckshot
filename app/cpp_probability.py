import ctypes
import os
from pathlib import Path

class ProbabilityCalculator:
    def __init__(self):
        
        lib_path = Path(__file__).parent.parent / "libprobability.so"
        
        if not lib_path.exists():
            print("C++ library not found, using Python fallback")
            self.use_cpp = False
            return
        
        self.lib = ctypes.CDLL(str(lib_path))
        self.use_cpp = True
        
        # Определение типов аргументов
        self.lib.calculate_probability.argtypes = [ctypes.c_int, ctypes.c_int]
        self.lib.calculate_probability.restype = ctypes.c_double
        
        self.lib.calculate_unknown_probability.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int]
        self.lib.calculate_unknown_probability.restype = ctypes.c_double
        
        self.lib.simulate_shot.argtypes = [ctypes.c_int, ctypes.c_int]
        self.lib.simulate_shot.restype = ctypes.c_int
        
        
        class ProbabilityResult(ctypes.Structure):
            _fields_ = [
                ("probability", ctypes.c_double),
                ("live_remaining", ctypes.c_int),
                ("blank_remaining", ctypes.c_int),
                ("total_remaining", ctypes.c_int)
            ]
        
        self.ProbabilityResult = ProbabilityResult
        self.lib.analyze_sequence.argtypes = [ctypes.POINTER(ctypes.c_int), ctypes.c_int, ctypes.c_int, ctypes.c_int]
        self.lib.analyze_sequence.restype = ctypes.POINTER(ProbabilityResult)
        
        self.lib.free_result.argtypes = [ctypes.POINTER(ProbabilityResult)]
        self.lib.free_shots.argtypes = [ctypes.POINTER(ctypes.c_int)]
    
    def calculate_probability(self, live_remaining, blank_remaining): # Расчет вероятности боевого выстрела
        if not self.use_cpp:
            # Python fallback
            total = live_remaining + blank_remaining
            if total == 0:
                return 0.0
            return (live_remaining / total) * 100.0
        
        return self.lib.calculate_probability(live_remaining, blank_remaining)
    
    def calculate_unknown_probability(self, live_remaining, blank_remaining, unknown_positions): # расчет вероятности для неизвестных позиций
        if not self.use_cpp:
            total = live_remaining + blank_remaining
            if unknown_positions == 0 or total == 0:
                return 0.0
            return (live_remaining / total) * 100.0
        
        return self.lib.calculate_unknown_probability(live_remaining, blank_remaining, unknown_positions)
    
    def simulate_shot(self, live_remaining, blank_remaining): # Монте-Карло симуляция одного выстрела
        if not self.use_cpp:
            import random
            total = live_remaining + blank_remaining
            if total == 0:
                return -1
            return 1 if random.randint(0, total - 1) < live_remaining else 0
        
        return self.lib.simulate_shot(live_remaining, blank_remaining)
    
    def analyze_sequence(self, sequence, live_total, blank_total):
        if not self.use_cpp:
            lived = sum(1 for x in sequence if x == 1)
            blanked = sum(1 for x in sequence if x == 0)
            live_remaining = live_total - lived
            blank_remaining = blank_total - blanked
            total = live_remaining + blank_remaining
            prob = (live_remaining / total * 100) if total > 0 else 0
            return {
                'probability': prob,
                'live_remaining': live_remaining,
                'blank_remaining': blank_remaining,
                'total_remaining': total
            }
        
        seq_array = (ctypes.c_int * len(sequence))(*sequence)
        result_ptr = self.lib.analyze_sequence(seq_array, len(sequence), live_total, blank_total)
        
        result = {
            'probability': result_ptr.contents.probability,
            'live_remaining': result_ptr.contents.live_remaining,
            'blank_remaining': result_ptr.contents.blank_remaining,
            'total_remaining': result_ptr.contents.total_remaining
        }
        
        self.lib.free_result(result_ptr)
        return result
    
    def monte_carlo_prediction(self, live_remaining, blank_remaining, num_simulations=10000): # Монте-Карло предсказание следующих N выстрелов
        if not self.use_cpp:
            import random
            results = {'live': 0, 'blank': 0}
            for _ in range(num_simulations):
                total = live_remaining + blank_remaining
                if total == 0:
                    break
                if random.randint(0, total - 1) < live_remaining:
                    results['live'] += 1
                else:
                    results['blank'] += 1
            return results
        
        shots_ptr = self.lib.simulate_shots(live_remaining, blank_remaining, num_simulations)
        
        
        return {'live': live_remaining, 'blank': blank_remaining}  # Упрощенно

# Глобальный экземпляр
cpp_prob = ProbabilityCalculator()