# Parity report: openplc-runtime

- Upstream revision: `9fb5e1a29b574806f5aea3a4e78202c7a5d658ee`
- QNX target: `QNX qnx-target 8.0.0 2026/06/05-16:26:03EDT x86pc x86_64`
- Linux target: `Linux linux-host 6.8.0-147-generic #147-Ubuntu SMP PREEMPT_DYNAMIC Thu Sep 24 11:33:16 UTC 2026 x86_64 x86_64 x86_64 GNU/Linux`
- Result: **no unexplained difference** (exit 0)

| Class | Tests |
|---|---:|
| qnx-only-fail | 2 |
| missing-on-qnx | 0 |
| both-fail | 21 |
| qnx-only-pass | 0 |
| missing-on-linux | 0 |
| both-pass | 482 |

## qnx-only-fail

| Test | Linux | QNX | Reason |
|---|---|---|---|
| `tests.pytest.discovery.test_etherdog_manager::test_leftover_etherdog_is_killed` | pass | fail | port-gap: The EtherDOG manager finds a leftover EtherCAT helper by reading the executable link of every running process under /proc/<pid>/exe. That entry is Linux procfs; QNX 8.0 procfs names the executable in /proc/<pid>/exefile instead, so on QNX the search returns an empty list and the test's leftover process is never found. The port has not adapted this lookup because EtherCAT is disabled in its QNX build; it is the place to change if EtherCAT is ever enabled on QNX. |
| `tests.pytest.discovery.test_etherdog_manager::test_session_file_is_not_written_through_a_symlink` | pass | fail | environment: The test's fixture creates its folder under /tmp and then makes a symbolic link inside it. On the QNX target image used for this run, /tmp is itself a link to /data/var/tmp, and creating a symlink through that link fails with ENOSYS, while the same call on /data/var/tmp succeeds. Setting TMPDIR does not help because the fixture names /tmp directly. The runtime itself never creates symlinks under /tmp, so the failure comes from the target's file-system layout, not from the code under test. |

## both-fail

| Test | Linux | QNX | Reason |
|---|---|---|---|
| `core.src.drivers.plugins.python.modbus_slave.test_modbus_slave::test_input_registers_out_of_range` | fail | fail | — |
| `core.src.drivers.plugins.python.modbus_slave.test_openplc_input_registers_datablock::test_datablock_invalid_sba` | fail | fail | — |
| `core.src.drivers.plugins.python.modbus_slave.test_openplc_input_registers_datablock::test_datablock_read_out_of_range` | fail | fail | — |
| `core.src.drivers.plugins.python.modbus_slave.test_openplc_input_registers_datablock::test_read_negative_index` | fail | fail | — |
| `core.src.drivers.plugins.python.modbus_slave.test_openplc_input_registers_datablock::test_read_past_modbus_block_size` | fail | fail | — |
| `core.src.drivers.plugins.python.modbus_slave.test_openplc_input_registers_datablock::test_read_zero_length` | fail | fail | — |
| `tests.pytest.modbus_master.test_modbus_master_plugin::test_init_success` | fail | fail | — |
| `tests.pytest.modbus_master.test_modbus_master_plugin::test_start_loop_success` | fail | fail | — |
| `tests.pytest.modbus_master.test_modbus_master_plugin::test_stop_loop_success` | fail | fail | — |
| `tests.pytest.modbus_master.test_modbus_slave_device::test_connect_with_retry_stops` | error | error | — |
| `tests.pytest.modbus_master.test_modbus_slave_device::test_connect_with_retry_success` | error | error | — |
| `tests.pytest.modbus_master.test_modbus_slave_device::test_ensure_connection_reconnects` | error | error | — |
| `tests.pytest.modbus_master.test_modbus_slave_device::test_ensure_connection_uses_existing` | error | error | — |
| `tests.pytest.modbus_master.test_modbus_slave_device::test_get_sba_access_details_boolean` | error | error | — |
| `tests.pytest.modbus_master.test_modbus_slave_device::test_get_sba_access_details_word_output` | error | error | — |
| `tests.pytest.modbus_master.test_modbus_slave_device::test_read_data_for_modbus_write_boolean` | error | error | — |
| `tests.pytest.modbus_master.test_modbus_slave_device::test_read_data_for_modbus_write_word` | error | error | — |
| `tests.pytest.modbus_master.test_modbus_slave_device::test_update_iec_buffer_from_modbus_data_boolean` | error | error | — |
| `tests.pytest.modbus_master.test_modbus_slave_device::test_update_iec_buffer_from_modbus_data_word` | error | error | — |
| `tests.pytest.modbus_slave.test_openplc_input_registers_datablock::test_datablock_invalid_sba` | fail | fail | — |
| `tests.pytest.modbus_slave.test_openplc_input_registers_datablock::test_read_zero_length` | fail | fail | — |
