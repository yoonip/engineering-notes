#ifndef UNO_PSV_INTERNAL_H
#define UNO_PSV_INTERNAL_H

#include <stdint.h>
#include "atmega328p_regs.h"
#include "psv_proto.h"

/* Early reset bytes captured in startup_capture.S (.noinit_blackbox) */
extern volatile uint8_t g_early_optiboot_r2;
extern volatile uint8_t g_early_mcusr_raw;

/* Persistent Blackbox stored in .noinit_blackbox */
extern struct psv_crash_blackbox g_blackbox;

/* Monotonic 32-bit Timer1 overflow counter & current command tracker */
extern volatile uint32_t g_t1_overflows;
extern volatile uint8_t  g_current_cmd;
extern volatile uint8_t  g_wdt_metrology_active;
extern volatile uint8_t  g_wdt_sleep_probe_active;
extern volatile uint8_t  g_wdt_sleep_edge_seen;

uint32_t psv_uptime_ticks(void);
uint32_t psv_atomic_t1_cycles32(void);
void     psv_delay_us_t1(uint16_t us);

/* full_die_peripherals.c (Stages 11..16) */
void     psv_run_dfs_sweep(struct psv_rsp_dfs_sweep *rsp);
void     psv_run_sleep_Characterization(struct psv_rsp_sleep_prof *rsp);
void     psv_run_nvm_characterization(struct psv_rsp_nvm_char *rsp);
void     psv_run_acomp_crossbar(struct psv_rsp_acomp_cross *rsp);
void     psv_run_bus_loopback(struct psv_rsp_bus_loop *rsp);
void     psv_run_pwm_and_patterns(struct psv_rsp_pwm_capture *rsp);

/* watchdog_blackbox.c */
void     psv_blackbox_boot_init(void);
void     psv_blackbox_read(struct psv_crash_blackbox *out, uint8_t clear_after);
void     psv_fault_arm_and_hang(uint8_t fault_tag) __attribute__((noreturn));
void     psv_fault_deadlock_target(uint8_t fault_tag) __attribute__((noinline, used, noreturn));

/* silicon_id_bist.c */
void     psv_collect_silicon_id(struct psv_rsp_silicon_id *out, uint8_t boot_osccal);
void     psv_run_bist(struct psv_rsp_bist *out);
uint8_t  psv_flash_read_byte(uint16_t flash_addr);
uint8_t  psv_eeprom_read_byte(uint16_t ee_addr);

/* metrology_timing.c */
void     psv_measure_sync_and_icp1(const struct psv_req_sync_latency *req,
                                   struct psv_rsp_sync_latency *rsp);
uint8_t  psv_scan_pins(struct psv_pin_entry *entries, uint8_t max_entries);
uint8_t  psv_measure_wdt_clock(uint8_t windows,
                               struct psv_rsp_wdt_trim_hdr *hdr,
                               uint16_t *offsets_from_min_out);
void     psv_wdt_metrology_tick_isr(void);

/* shmoo_characterization.c */
void     psv_adc_shmoo_point(const struct psv_req_adc_shmoo *req,
                             struct psv_rsp_adc_shmoo *rsp);
void     psv_read_settled_telemetry(uint16_t *bg_raw, uint16_t *vcc_mv, uint16_t *temp_raw);
void     psv_run_workload_stress(uint8_t mode, uint16_t duration_ms,
                                 struct psv_rsp_telemetry *tel_after,
                                 uint32_t *ops_completed);
void     psv_uart_margin_burst(uint8_t test_u2x, uint16_t test_ubrr,
                               uint8_t burst_frames, uint8_t pattern_id,
                               uint8_t *rx_valid_out, uint8_t *rx_fe0_out,
                               uint8_t *rx_dor0_out, uint8_t *rx_bytes_out);

#endif /* UNO_PSV_INTERNAL_H */
